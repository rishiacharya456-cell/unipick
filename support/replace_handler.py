"""
Replacement / Exchange flow handler for chat/websocket consumers.
Only supports replacement with SAME product. Option 2 (other product) disabled.
"""

from __future__ import annotations

import json
import logging
from decimal import Decimal
from typing import Any, Dict, Optional, Callable, Coroutine, List, Union

from asgiref.sync import sync_to_async
from django.utils import timezone

logger = logging.getLogger(__name__)

DEFAULT_DECIMAL = Decimal("0.00")
DEFAULT_CATEGORY_ICON = "https://example.com/default-category.png"
DEFAULT_PRODUCT_ICON = "https://example.com/default-product.png"

def safe_decimal(val):
    try:
        return Decimal(str(val))
    except Exception:
        return DEFAULT_DECIMAL

def is_valid_reason(rt: str) -> bool:
    return isinstance(rt, str) and len(rt.split()) >= 2

def _normalize_phone_digits(phone: str) -> str:
    return ''.join(filter(str.isdigit, phone))

# Dummy placeholders for async DB functions (replace with actual implementations)
async def list_user_orders(user, limit=10): return []
async def get_order_for_user(order_id, user): return None
async def get_order_items(order): return []
async def mark_order_item_replaced(order_item_id): pass
async def create_order_item(**kwargs): return {"id": 123}
async def adjust_order_total(order_id, diff): pass
async def create_replacement_refund_record(kwargs): pass
async def get_all_categories(): return []
async def get_category_by_id(cat_id): return {"id": cat_id, "name": "Category"}
async def get_products_by_category(cat_id, limit=None): return []
async def _get_main_image_url_for_product(pid): return None

class ReplaceFlowHandler:
    VAT_RATE = Decimal("0.13")
    COD_FEE = Decimal("10.00")

    def __init__(self, consumer_or_send: Union[object, Callable[..., Coroutine]], user: Any):
        self.user = user
        self.state: Dict[str, Any] = {}

        if hasattr(consumer_or_send, "_send_bot") and callable(getattr(consumer_or_send, "_send_bot")):
            self._send_bot_func = consumer_or_send._send_bot
            self._raw_send = getattr(consumer_or_send, "send", None)
        elif hasattr(consumer_or_send, "send") and callable(getattr(consumer_or_send, "send")):
            async def _wrap_bot(msg: str, extra: Optional[Dict[str, Any]] = None):
                payload = {"type": "bot", "sender": "UniPick Assistant", "message": msg, "timestamp": timezone.now().isoformat()}
                if extra:
                    payload["extra"] = extra
                await consumer_or_send.send(json.dumps(payload))
            self._send_bot_func = _wrap_bot
            self._raw_send = consumer_or_send.send
        elif callable(consumer_or_send):
            self._send_bot_func = consumer_or_send
            self._raw_send = None
        else:
            async def _noop(msg: str, extra: Optional[Dict[str, Any]] = None):
                logger.warning("ReplaceFlowHandler: no send available. message=%s", msg)
            self._send_bot_func = _noop
            self._raw_send = None

    async def send_bot(self, message: str, extra: Optional[Dict[str, Any]] = None):
        try:
            await self._send_bot_func(message, extra)
        except Exception:
            logger.exception("send_bot failed")

    # =========================================================
    # Replacement flow starts here
    # =========================================================
    async def start_replace_flow(self, order_id: Optional[int] = None) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        if order_id is None:
            orders = await list_user_orders(self.user, limit=10)
            if self._raw_send:
                try:
                    await self._raw_send(json.dumps({"type": "order_list", "orders": orders}))
                except Exception:
                    logger.exception("start_replace_flow: _raw_send failed")
            else:
                lines = []
                for o in orders:
                    img_hint = "[img]" if o.get("first_product_image") else ""
                    lines.append(f"#{o.get('id')} — {o.get('status')} {img_hint}\n{ o.get('first_product_name') } • Rs.{o.get('first_product_price')}")
                await self.send_bot("Here are your recent orders:\n" + "\n\n".join(lines))
            return None, None

        order = await get_order_for_user(order_id, self.user)
        if not order:
            return None, "Order not found."

        if str(getattr(order, "status", "")).lower() != "delivered":
            return None, f"Replacement allowed only after delivery. Current: {order.status}"

        items = await get_order_items(order)
        if not items:
            return None, "No items found in order."

        ctx = {
            "order_id": order.id,
            "user_id": (self.user.id if self.user else None),
            "items": items,
            "step": "product_selection",
            "created_at": timezone.now().isoformat(),
        }
        return ctx, None

    start_replace = start_replace_flow

    async def handle(self, ctx: Dict[str, Any], lowered: str, raw_text: str) -> Optional[Dict[str, Any]]:
        try:
            step = ctx.get("step")
            token = (lowered or "").strip()
            raw = (raw_text or "").strip()

            if token in ("cancel", "exit", "stop"):
                await self.send_bot("❌ Replacement process cancelled. How else can I help?")
                return None

            # ---------- product_selection ----------
            if step == "product_selection":
                items = ctx.get("items", []) or []
                selected = None

                if token.isdigit():
                    idx = int(token) - 1
                    if 0 <= idx < len(items):
                        selected = items[idx]
                else:
                    for it in items:
                        name = (it.get("product__name") or "").lower()
                        if token and token in name:
                            selected = it
                            break

                if not selected:
                    if items:
                        message = f"Please select the **number** of the item you wish to replace from Order **#{ctx.get('order_id')}**:\n\n"
                        for i, item in enumerate(items, 1):
                            product_name = item.get('product__name', 'Product')
                            quantity = item.get('quantity', 0)
                            item_id = item.get('id', 'N/A')
                            message += f"**{i}.** {product_name} (Qty: {quantity}) — ID: **{item_id}**\n"
                            if item.get('image'):
                                message += "[image available]\n"
                        await self.send_bot(message)
                        return ctx
                    await self.send_bot("❌ Invalid item selection. Reply with **item number** or **product name snippet**.")
                    return ctx

                ctx["selected_item"] = {
                    "order_item_id": selected.get("id"),
                    "product_name": selected.get("product__name"),
                    "price": str(selected.get("price") or "0"),
                    "quantity": int(selected.get("quantity") or 1),
                    "image": selected.get("image")
                }
                ctx["step"] = "choose_same_or_other"
                self.state["step"] = "choose_same_or_other"
                await self.send_bot(
                    f"You selected **{ctx['selected_item']['product_name']}**.\n"
                    "Do you want:\n**1) Replace with SAME product**\n**2) Replace with OTHER product**\nReply with **'1'**."
                )
                return ctx

            # ---------- choose_same_or_other ----------
            if step == "choose_same_or_other":
                if token in ("1", "same", "same product"):
                    ctx["replace_choice"] = "same"
                    ctx["step"] = "reason_same"
                    self.state["step"] = "reason_same"
                    await self.send_bot(
                        "Please choose reason (1-7) or type reason:\n"
                        "1) Wrong Product Delivered\n"
                        "2) Product Damaged\n"
                        "3) Product Not Working\n"
                        "4) Size Issue\n"
                        "5) Quality Issue\n"
                        "6) Different Color Sent\n"
                        "7) Other"
                    )
                    return ctx

                # OPTION 2 disabled
                await self.send_bot("⚠️ Sorry, replacing with another product is currently unavailable. Please reply with **'1'** to replace with the SAME product.")
                return ctx

            # ---------- reason_same ----------
            if step == "reason_same":
                reasons_map = {
                    "1": "Wrong Product Delivered", "2": "Product Damaged", "3": "Product Not Working",
                    "4": "Size Issue", "5": "Quality Issue", "6": "Different Color Sent", "7": "Other"
                }
                rt = raw
                if rt in reasons_map:
                    reason_text = reasons_map[rt]
                    if rt == "7":
                        ctx["step"] = "reason_same_other"
                        self.state["step"] = "reason_same_other"
                        await self.send_bot("Enter your detailed reason (min 2 words).")
                        return ctx
                elif is_valid_reason(rt):
                    reason_text = rt
                else:
                    await self.send_bot("⚠️ Provide a valid reason (choose 1-7 or type detailed reason).")
                    return ctx

                ctx["reason"] = reason_text
                ctx["step"] = "collect_address_same"
                self.state["step"] = "collect_address_same"
                await self.send_bot("Please provide **pickup address** and **contact number**. Use: `address: <your address> ; phone: <number>`")
                return ctx

            if step == "reason_same_other":
                rt = raw
                if not is_valid_reason(rt):
                    await self.send_bot("⚠️ Provide a valid reason (min 2 words).")
                    return ctx
                ctx["reason"] = rt
                ctx["step"] = "collect_address_same"
                self.state["step"] = "collect_address_same"
                await self.send_bot("Please provide **pickup address** and **contact number**. Use: `address: <your address> ; phone: <number>`")
                return ctx

            # ---------- collect_address ----------
            if step == "collect_address_same":
                inline = raw
                addr = ""
                phone = ""

                if inline.lower().startswith("address:"):
                    parts = inline.split(";")
                    for p in parts:
                        p = p.strip()
                        if p.lower().startswith("address:"):
                            addr = p.split(":", 1)[1].strip()
                        elif p.lower().startswith("phone:"):
                            phone = _normalize_phone_digits(p.split(":", 1)[1])

                if not addr or len(addr) < 10 or not phone or len(phone) < 8:
                    await self.send_bot("❌ Invalid address or phone format. Use: `address: <your address> ; phone: <number>`")
                    return ctx

                ctx["address"] = {"address_text": addr, "phone": phone}
                ctx["step"] = "confirm_replacement"
                self.state["step"] = "confirm_replacement"

                sel = ctx.get("selected_item", {})
                rep = sel  # SAME product only

                original_price = safe_decimal(sel.get("price")) * safe_decimal(sel.get("quantity"))
                replacement_price = safe_decimal(rep.get("price")) * safe_decimal(sel.get("quantity"))
                diff = replacement_price - original_price

                summary = (
                    f"📝 **Replacement Summary**\n"
                    f"Original: **{sel.get('product_name')}** (Qty: {sel.get('quantity')}, Rs.{original_price})\n"
                    f"New: **{rep.get('product_name')}** (Qty: {sel.get('quantity')}, Rs.{replacement_price})\n"
                    f"Reason: {ctx.get('reason')}\n"
                    f"Pickup Address: {addr}\n"
                    f"Phone: {phone}\n"
                )

                if diff > DEFAULT_DECIMAL:
                    summary += f"**Price Difference DUE:** Rs.{diff} (Payment method will be [COD/Online])."
                elif diff < DEFAULT_DECIMAL:
                    summary += f"**Refund DUE:** Rs.{abs(diff)}. Refund will be processed upon successful return."
                else:
                    summary += "**No Price Difference.**"

                await self.send_bot(summary + "\n\n**Confirm replacement? (yes/no)**")
                return ctx

            # ---------- confirm_replacement ----------
            if step == "confirm_replacement":
                if token in ("confirm", "yes", "y"):
                    sel = ctx.get("selected_item", {})
                    rep = sel

                    original_price = safe_decimal(sel.get("price")) * safe_decimal(sel.get("quantity"))
                    replacement_price = safe_decimal(rep.get("price")) * safe_decimal(rep.get("quantity", sel.get("quantity", 1)))

                    await mark_order_item_replaced(sel.get("order_item_id"))

                    try:
                        new_item_info = await create_order_item(
                            order_id=ctx.get("order_id"),
                            product_id=rep.get("id"),
                            quantity=sel.get("quantity"),
                            price=safe_decimal(rep.get("price"))
                        )
                    except Exception:
                        logger.exception("Failed creating replacement order item for order=%s", ctx.get("order_id"))
                        new_item_info = {"id": None}

                    await self.send_bot(
                        "✅ **Replacement request CONFIRMED.**\n"
                        f"Pickup for **{sel.get('product_name')}** is scheduled.\n"
                        f"New item **{rep.get('product_name')}** is being processed (ID: {new_item_info.get('id')}).\n"
                        "We will notify you about pickup and delivery timings shortly."
                    )
                    return None

                if token in ("cancel", "no", "n"):
                    await self.send_bot("❌ Replacement request CANCELLED. How else can I help?")
                    return None

                await self.send_bot("Invalid response. Reply with **'confirm'** or **'cancel**'.")
                return ctx

            # fallback
            await self.send_bot("I seem to have lost my place. Please start the replacement process again.")
            return None

        except Exception as e:
            logger.error("FATAL ERROR in ReplaceFlowHandler.handle at step %s: %s", ctx.get("step"), e, exc_info=True)
            await self.send_bot("🚨 An internal error occurred. Flow reset. Please contact an agent if this continues.")
            return None

    # -----------------------
    # Static wrapper for consumers
    # -----------------------
    @staticmethod
    async def handle_flow(current_step: str, lowered: str, raw_text: str, ctx: Dict[str, Any], user: Any, send_bot: Union[object, Callable[..., Coroutine]]):
        handler = ReplaceFlowHandler(send_bot, user)
        if current_step == "product_selection" and not (lowered or raw_text):
            order_id = ctx.get('order_id')
            items = ctx.get('items', [])
            if items:
                try:
                    message = f"Please select the **number** of the item you wish to replace from Order **#{order_id}**:\n\n"
                    for i, item in enumerate(items, 1):
                        product_name = item.get('product__name', 'Product')
                        quantity = item.get('quantity', 0)
                        item_id = item.get('id', 'N/A')
                        message += f"**{i}.** {product_name} (Qty: {quantity}) — ID: **{item_id}**\n"
                        if item.get('image'):
                            message += "[image available]\n"
                    await handler.send_bot(message)
                    ctx["step"] = "product_selection"
                    handler.state["step"] = "product_selection"
                    return ctx
                except Exception:
                    logger.exception("ReplaceFlowHandler: initial product selection display failed")
                    return None
            return None
        return await handler.handle(ctx, lowered, raw_text)
