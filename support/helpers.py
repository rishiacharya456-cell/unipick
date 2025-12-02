import re
import base64
from decimal import Decimal, InvalidOperation
from django.core.files.base import ContentFile
from asgiref.sync import sync_to_async

from shop.models import Refund
from .models import OrderReturn


# -----------------------------------------------------
# CLEAN PHONE
# -----------------------------------------------------
def clean_phone(phone):
    if not phone:
        return ""
    return re.sub(r"\D", "", str(phone))


# -----------------------------------------------------
# SAFE DECIMAL
# -----------------------------------------------------
def _safe_decimal(value):
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0.00")


# -----------------------------------------------------
# VALIDATE RETURN REASON
# -----------------------------------------------------
def is_valid_reason(reason: str):
    if not reason:
        return False
    return len(reason.strip()) >= 3  # simple rule


# -----------------------------------------------------
# DECODE BASE64 → IMAGE FILE
# -----------------------------------------------------
def decode_base64_image(data):
    """
    Accepts base64 string like "data:image/png;base64,AAAA..."
    Returns Django ContentFile
    """
    if not data or not data.startswith("data:"):
        return None

    try:
        format, imgstr = data.split(";base64,")
        ext = format.split("/")[-1]
        return ContentFile(base64.b64decode(imgstr), name=f"qr.{ext}")
    except Exception:
        return None


# -----------------------------------------------------
# NORMALIZE BANK PAYLOAD (clean input)
# -----------------------------------------------------
def normalize_bank_payload(payload):
    if not isinstance(payload, dict):
        return {}

    return {
        "bank_name": payload.get("bank_name", "").strip(),
        "account_number": payload.get("account_number", "").strip(),
        "account_holder": payload.get("account_holder", "").strip(),
        "phone_number": clean_phone(payload.get("phone_number", "")),
    }


# -----------------------------------------------------
# CREATE RETURN + REFUND (sync)
# -----------------------------------------------------
@sync_to_async
def _create_return_and_refund_sync(
    user,
    order,
    order_item,
    product_name,
    refund_method,
    reason,
    refund_kwargs,
):
    """
    This function:
    1. Creates OrderReturn
    2. Creates Refund
    """

    # ---- CREATE RETURN ----
    return_obj = OrderReturn.objects.create(
        user=user,
        order=order,
        order_item=order_item,
        product_name=product_name,
        reason=reason,
    )

    # ---- CREATE REFUND ----
    refund_obj = Refund.objects.create(
        user=user,
        order=order,
        return_request=return_obj,
        **refund_kwargs,
    )

    return return_obj, refund_obj
