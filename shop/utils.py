# shop/utils.py

from django.utils import timezone
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from .models import (
    RiderNotification,
    Product,
    ProductRecommendation,
    Order
)


# -----------------------------------------------------
# SHIPPING & TAX
# -----------------------------------------------------

def calculate_shipping_cost(distance):
    """Calculate shipping cost based on distance."""
    if distance <= 10:
        return 100
    elif distance <= 20:
        return 200
    return 300


def calculate_tax(total_price):
    """Calculate the tax for the order."""
    tax_rate = 0.13
    return total_price * tax_rate


# -----------------------------------------------------
# NOTIFY RIDER (Websocket + DB Save)
# -----------------------------------------------------

def notify_rider(rider_id, message):
    """Send real-time WebSocket notification to the rider + save to DB."""
    channel_layer = get_channel_layer()
    group_name = f"rider_{rider_id}"

    # WebSocket push
    async_to_sync(channel_layer.group_send)(
        group_name,
        {
            "type": "rider_notification",
            "message": message
        }
    )

    # Save notification in DB
    RiderNotification.objects.create(
        rider_id=rider_id,
        message=message,
        created_at=timezone.now()
    )


# -----------------------------------------------------
# NOTIFY CUSTOMER
# -----------------------------------------------------

def notify_customer(order_id, message):
    """Send real-time WebSocket notification to the customer."""
    channel_layer = get_channel_layer()

    async_to_sync(channel_layer.group_send)(
        f"order_{order_id}",
        {
            "type": "send_notification",
            "message": message,
        }
    )

    print(f"✅ Sent message to order_{order_id}: {message}")


# -----------------------------------------------------
# PRODUCT SUGGESTION
# -----------------------------------------------------

def get_suggested_products(product=None, limit=4):
    """Return recommended products or fallback items."""
    if product:
        recs = ProductRecommendation.objects.filter(
            base_product=product
        ).order_by('-score')[:limit]

        if recs.exists():
            return [r.recommended_product for r in recs]

        # fallback by category
        return Product.objects.filter(
            category=product.category
        ).exclude(id=product.id)[:limit]

    # General fallback for trending items
    return Product.objects.filter(is_trending=True)[:limit]


# -----------------------------------------------------
# SEND ADMIN NOTIFICATION
# -----------------------------------------------------

def send_admin_notification(title, message, order_id=None):
    """Send real-time admin notification."""
    channel_layer = get_channel_layer()

    async_to_sync(channel_layer.group_send)(
        "admin_notifications",
        {
            "type": "send_admin_notification",
            "title": title,
            "message": message,
            "order_id": order_id,
        }
    )


def broadcast_admin_stats():
    """Broadcast live dashboard statistics to admin panel."""
    today = timezone.now().date()

    # Today total orders
    today_orders = Order.objects.filter(created_at__date=today).count()

    # Orders assigned to rider today
    assigned_today = Order.objects.filter(
        created_at__date=today,
        assigned_rider__isnull=False
    ).count()

    # Orders not assigned to any rider today
    not_assigned = Order.objects.filter(
        created_at__date=today,
        assigned_rider__isnull=True
    ).count()

    # FIXED — correct case "Pending"
    pending = Order.objects.filter(status="Pending").count()

    # All time assigned orders
    total_assigned = Order.objects.filter(
        assigned_rider__isnull=False
    ).count()

    channel_layer = get_channel_layer()

    async_to_sync(channel_layer.group_send)(
        "admin_notifications",
        {
            "type": "send_admin_stats",
            "today_orders": today_orders,
            "assigned_today": assigned_today,
            "not_assigned": not_assigned,
            "pending": pending,
            "total_assigned": total_assigned,
        }
    )
