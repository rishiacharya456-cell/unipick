# support/return_handler.py
import json
import logging
from decimal import Decimal
from asgiref.sync import sync_to_async
from django.utils import timezone
from shop.models import Order, OrderItem
from django.core.exceptions import ObjectDoesNotExist # Import specific exception
from .models import OrderReturn

from .helpers import (
    normalize_bank_payload,
    clean_phone,
    decode_base64_image,
    _create_return_and_refund_sync,
    _safe_decimal,
    is_valid_reason,
)

logger = logging.getLogger(__name__)


class ReturnService:

    # -------------------------------------------------
    # STRUCTURED EVENTS (bank form, qr, saved methods)
    # -------------------------------------------------
    @staticmethod
    async def handle_structured(event, data, ctx, user, send_bot):
        """
        Structured form uploads: bank_form, qr_upload, saved_method.
        """

        # ---- BANK FORM ----
        if event == "bank_form":
            payload = ReturnService._extract_payload(data)
            normalized = normalize_bank_payload(payload)

            ctx["method"] = "Bank Transfer"
            ctx["bank_data"] = normalized
            ctx["step"] = "confirm_return"

            summary = (
                "✅ Bank details received:\n"
                f"• Bank: {normalized.get('bank_name')}\n"
                f"• Account: {normalized.get('account_number')}\n"
                f"• Holder: {normalized.get('account_holder')}\n"
                f"• Phone: {normalized.get('phone_number')}\n\n"
                "Confirm return? (yes/no)"
            )
            await send_bot(summary)
            return ctx

        # ---- QR UPLOAD ----
        if event == "qr_upload":
            payload = ReturnService._extract_payload(data)
            file_val = payload.get("qr_image") or payload.get("file_url") or payload.get("base64")

            ctx["method"] = "QR"
            ctx["bank_data"] = {"qr_image": file_val}
            ctx["step"] = "confirm_return"
            await send_bot("✅ QR uploaded. Confirm return? (yes/no)")
            return ctx

        # ---- SAVED METHOD ----
        if event == "use_saved_method":
            payload = ReturnService._extract_payload(data)
            m_id = payload.get("id")

            ctx["method"] = "Saved Method"
            ctx["saved_method_id"] = m_id
            ctx["step"] = "confirm_return"
            await send_bot("✔ Saved payment method selected. Confirm return? (yes/no)")
            return ctx

        return ctx

    # -------------------------------------------------
    # RETURN FLOW STEPS
    # -------------------------------------------------
    @staticmethod
    async def handle_flow(step, lowered, raw_text, ctx, user, send_bot):
        """
        Handles:
            product_selection
            reason
            method
            bank_form
            qr_form
            confirm_return
        """

        # -------------------------------
        # PRODUCT SELECTION
        # -------------------------------
        if step == "product_selection":
            # FIX 1: Pass the user object for reliable Order fetching
            updated = await ReturnService._step_product_selection(lowered, ctx, user, send_bot) 
            return updated

        # -------------------------------
        # REASON
        # -------------------------------
        if step == "reason":
            reason = raw_text.strip()
            if not is_valid_reason(reason):
                await send_bot("⚠️ Please provide a valid reason.")
                return ctx

            ctx["reason"] = reason
            ctx["step"] = "method"

            await send_bot(
                "💳 Choose refund method:\n"
                "• bank\n• qr\n• saved\n• unipick"
            )
            return ctx

        # -------------------------------
        # METHOD
        # -------------------------------
        if step == "method":
            updated = await ReturnService._step_method(lowered, ctx, send_bot)
            return updated

        # -------------------------------
        # BANK FORM (raw text)
        # -------------------------------
        if step == "bank_form":
            updated = await ReturnService._step_bank_form(raw_text, ctx, send_bot)
            return updated

        # -------------------------------
        # QR FORM
        # -------------------------------
        if step == "qr_form":
            updated = await ReturnService._step_qr_form(raw_text, ctx, send_bot)
            return updated

        # -------------------------------
        # CONFIRM RETURN
        # -------------------------------
        if step == "confirm_return":
            updated = await ReturnService._step_confirm(ctx, lowered, user, send_bot)
            return updated

        # fallback
        await send_bot("⚠️ Something went wrong. Type 'return' to restart.")
        return None

    # -------------------------------------------------
    # FINAL SUBMISSION LOGIC
    # -------------------------------------------------
    @staticmethod
    async def _step_confirm(ctx, lowered, user, send_bot):
        if lowered in ("no", "cancel", "stop"):
            await send_bot("❌ Return cancelled.")
            return None

        if lowered not in ("yes", "confirm"):
            await send_bot("❓ Type yes or no.")
            return ctx

        # FINAL DB OPERATIONS
        result = await ReturnService._final_create(ctx, user, send_bot)
        return result

    @staticmethod
    async def _final_create(ctx, user, send_bot):
        """
        Creates:
        - return record
        - refund record
        - updates order status
        """

        try:
            order = await sync_to_async(Order.objects.get)(
                id=ctx["order_id"], user=user
            )
        except Exception:
            await send_bot("❌ Order not found.")
            return None

        # Product item
        selected = ctx.get("selected_item") or {}
        order_item = None
        if selected.get("id"):
            try:
                order_item = await sync_to_async(OrderItem.objects.get)(
                    id=selected["id"], order=order
                )
            except:
                pass

        # Calculate refund amount
        try:
            price = _safe_decimal(selected.get("price") or 0)
            qty = _safe_decimal(selected.get("quantity") or 1)
            amount = (price * qty).quantize(Decimal("0.01"))
        except:
            amount = Decimal("0.00")

        mapped_method = ctx.get("method")

        refund_kwargs = {
            "user": user,
            "order": order,
            "refund_amount": amount,
            "reason": ctx.get("reason", ""),
            "request_type": "Refund",
            "return_method": mapped_method,
            "status": "REFUND_REQUESTED",
        }

        bank_data = ctx.get("bank_data") or {}

        # BANK DETAILS
        if mapped_method == "Bank Transfer":
            refund_kwargs.update({
                "bank_name": bank_data.get("bank_name", ""),
                "account_number": bank_data.get("account_number", ""),
                "account_holder": bank_data.get("account_holder", ""),
                "phone_number": clean_phone(bank_data.get("phone_number")),
            })

        # QR
        elif mapped_method == "QR":
            qr_data = bank_data.get("qr_image")
            if qr_data and isinstance(qr_data, str) and qr_data.startswith("data:"):
                refund_kwargs["qr_image"] = decode_base64_image(qr_data)
            else:
                refund_kwargs["qr_image"] = qr_data

        # SAVED METHOD — left simple
        elif mapped_method == "Saved Method":
            refund_kwargs["saved_method_number"] = ctx.get("saved_method_id")

        # Create return + refund
        try:
            await _create_return_and_refund_sync(
                user=user,
                order=order,
                order_item=order_item,
                product_name=selected.get("product_name", "Item"),
                refund_method=mapped_method,
                reason=ctx.get("reason"),
                refund_kwargs=refund_kwargs,
            )
        except Exception as e:
            logger.exception("Refund creation failed")
            await send_bot("❌ Failed to create refund.")
            return None

        # Order status
        try:
            order.status = "Return Requested"
            await sync_to_async(order.save)()
        except:
            logger.exception("Order status update failed")

        await send_bot("✅ Return request submitted.")
        await send_bot("📄 Opening return page...", extra={"redirect": "/shop/refund"})
        return None

    # -------------------------------------------------
    # NEW / MISSING HELPERS (implemented to restore flow)
    # -------------------------------------------------
    @staticmethod
    async def _step_product_selection(lowered, ctx, user, send_bot): # ADD 'user' to signature
        """
        Expect either a digit (1-based) selecting from ctx['items'], or a product name.
        If ctx lacks 'items' but has order_id, fetch order items.
        """
        items = ctx.get("items") or []
        
        # Check if items need to be fetched (i.e., this is the first time entering this step)
        if not items and ctx.get("order_id"):
            
            try:
                order_id = ctx.get("order_id")
                
                # 1. Fetch the Order by ID and User (Ensures ownership)
                # Use the 'user' object passed in the function signature
                order = await sync_to_async(Order.objects.get)(
                    id=order_id, 
                    user=user 
                )
                
                # 2. Fetch all related OrderItems using the CORRECT related_name: 'items'
                item_queryset = await sync_to_async(list)(
                    order.items.select_related('product').all() # <-- FIX 2: Using the confirmed 'items' related_name
                )
                
                # 3. Map the retrieved ORM objects into the dictionary list
                for oi in item_queryset:
                    prod = getattr(oi, "product", None)
                    if not prod: continue # Skip if product is missing
                    
                    # Safer dictionary mapping
                    items.append({
                        "id": getattr(oi, "id", None),
                        "product__name": getattr(prod, "name", "Product Name Missing"),
                        "quantity": int(getattr(oi, "quantity", getattr(oi, "qty", 1))),
                        "price": str(getattr(oi, "price", getattr(oi, "unit_price", "0.00"))),
                        "image": getattr(getattr(prod, "image", None), "url", None) if prod else None
                    })
                    
                ctx["items"] = items
            
            except ObjectDoesNotExist:
                logger.error(f"_step_product_selection: Order {ctx.get('order_id')} not found for user {user.id}")
                await send_bot("❌ Order not found or you don't have permission to modify it.")
                return None # End the flow
                
            except Exception:
                logger.exception(f"_step_product_selection: Failed to fetch order items for Order {order_id}")
                await send_bot("⚠️ Data Error: Could not retrieve returnable items. Please contact an agent.")
                return None # End the flow

        if not items:
            await send_bot("⚠️ No items available to return for this order.")
            return None

        # user selected by index?
        sel = None
        if (lowered or "").strip().isdigit():
            idx = int(lowered.strip()) - 1
            if 0 <= idx < len(items):
                sel = items[idx]
        else:
            # Check for selection by name
            for it in items:
                name = (it.get("product__name") or "").lower()
                if (lowered or "") in name:
                    sel = it
                    break

        if not sel:
            # SEND LIST (This is the block that displays the products)
            lines = []
            for i, it in enumerate(items, 1):
                product_name = it.get('product__name') or "Unknown Product"
                price = it.get('price') or "0.00"
                qty = it.get('quantity') or 1
                
                lines.append(
                    f"**{i}. {product_name}**\n"
                    f"   - Quantity: x{qty}\n"
                    f"   - Price: Rs.{price}"
                )
            
            await send_bot(
                f"📦 Select product to return from Order **#{ctx.get('order_id')}** by typing its **number**:\n\n" + "\n".join(lines)
            )
            ctx["step"] = "product_selection"
            ctx["items"] = items
            return ctx

        # set selection
        ctx["selected_item"] = {
            "id": sel.get("id"),
            "product_name": sel.get("product__name"),
            "price": str(sel.get("price") or "0.00"),
            "quantity": int(sel.get("quantity") or 1),
            "image": sel.get("image")
        }
        ctx["step"] = "reason"
        await send_bot("Please provide reason for return (brief, min 2 words).")
        return ctx

    @staticmethod
    async def _step_method(lowered, ctx, send_bot):
        """
        Handle choice of refund method: 'bank', 'qr', 'saved', 'unipick'
        """
        if lowered in ("bank", "bank transfer", "banktransfer"):
            ctx["method"] = "Bank Transfer"
            ctx["step"] = "bank_form"
            # ask inline or form
            if True:
                # request structured bank form in frontends that support it
                try:
                    await send_bot("Please provide bank details using form (or inline): bank: <bank name>; account: <number>; holder: <name>; phone: <number>")
                except Exception:
                    pass
            return ctx

        if lowered in ("qr", "upi", "qrcode"):
            ctx["method"] = "QR"
            ctx["step"] = "qr_form"
            await send_bot("Please upload QR image or paste QR base64/data-url, or type 'qr: <image_url|base64>'")
            return ctx

        if lowered in ("saved", "saved method", "saved_method", "savedmethod"):
            ctx["method"] = "Saved Method"
            ctx["step"] = "confirm_return"
            await send_bot("Selected saved method. Confirm return? (yes/no)")
            return ctx

        if lowered in ("unipick", "wallet", "uni pick", "unipick cash"):
            ctx["method"] = "UniPick Cash"
            ctx["step"] = "confirm_return"
            await send_bot("Funds will be returned as UniPick Cash. Confirm? (yes/no)")
            return ctx

        await send_bot("Invalid method. Choose one of: bank, qr, saved, unipick")
        return ctx

    @staticmethod
    async def _step_bank_form(raw_text, ctx, send_bot):
        """
        Accept forms inline like:
          bank: <name>; account: <num>; holder: <name>; phone: <num>
        or attempt to parse JSON payload if provided.
        """
        payload = {}
        # try JSON
        try:
            payload = json.loads(raw_text)
        except Exception:
            # parse inline semicolon-separated
            try:
                parts = raw_text.split(";")
                for p in parts:
                    if ":" in p:
                        k, v = p.split(":", 1)
                        payload[k.strip().lower()] = v.strip()
            except Exception:
                payload = {}

        normalized = normalize_bank_payload(payload)
        # minimal validation
        if not normalized.get("account_number") or not normalized.get("bank_name"):
            await send_bot("⚠️ Bank details incomplete. Provide: bank: <name>; account: <number>; holder: <name>; phone: <number>")
            return ctx

        normalized["phone_number"] = clean_phone(normalized.get("phone_number"))
        ctx["bank_data"] = normalized
        ctx["step"] = "confirm_return"
        await send_bot("✅ Bank details recorded. Confirm return? (yes/no)")
        return ctx

    @staticmethod
    async def _step_qr_form(raw_text, ctx, send_bot):
        """
        Accept qr inline as 'qr: <url|base64>' or raw base64 payload or structured JSON.
        """
        payload = {}
        # try JSON
        try:
            payload = json.loads(raw_text)
        except Exception:
            # inline parsing
            if (raw_text or "").lower().startswith("qr:"):
                payload = {"qr_image": raw_text.split(":", 1)[1].strip()}
            else:
                payload = {"qr_image": raw_text.strip()}

        qr_val = payload.get("qr_image") if payload.get("qr_image") else payload.get("file_url") or None
        if not qr_val:
            await send_bot("⚠️ No QR data detected. Please upload or paste QR image or base64 data.")
            return ctx

        ctx["bank_data"] = {"qr_image": qr_val}
        ctx["step"] = "confirm_return"
        await send_bot("✅ QR recorded. Confirm return? (yes/no)")
        return ctx

    # -------------------------------------------------
    # HELPERS
    # -------------------------------------------------
    @staticmethod
    def _extract_payload(data):
        msg = data.get("message") if isinstance(data.get("message"), dict) else data.get("message") or data
        try:
            if isinstance(msg, str):
                return json.loads(msg)
            return msg or {}
        except:
            return {}