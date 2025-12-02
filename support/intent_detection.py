import re

def detect_intent(message):
    """
    Detect user's intent (return, replace, track, cancel, refund)
    and optionally extract an order ID from text.
    """
    msg = message.lower().strip()

    # Extract order ID like "order 23" or "#23"
    match = re.search(r'order\s*#?(\d+)', msg)
    order_id = int(match.group(1)) if match else None

    # Intent classification — ordered by priority to avoid overlap
    if any(word in msg for word in ["refund method", "bank", "upi", "account details"]):
        return "refund_method", order_id

    if any(word in msg for word in ["return", "send back", "back item"]):
        return "return", order_id

    if any(word in msg for word in ["replace", "exchange", "replacement"]):
        return "replace", order_id

    if any(word in msg for word in ["track", "status", "where", "delivery", "shipped"]):
        return "track", order_id

    if any(word in msg for word in ["cancel", "stop", "abort", "remove order"]):
        return "cancel", order_id

    if any(word in msg for word in ["agent", "support", "help", "customer care"]):
        return "agent", order_id

    return "unknown", order_id
