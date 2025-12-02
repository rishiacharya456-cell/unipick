from django.apps import AppConfig

class ShopConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'shop'

    def ready(self):
        import shop.signals
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

def notify_customer(order):
    """Send WebSocket message to customer after order update"""
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f"customer_{order.user.id}",  # same as consumer group name
        {
            "type": "send_notification",
            "message": f"🎉 Your order #{order.id} status is now: {order.status}"
        }
    )
    print(f"📨 WebSocket message sent to customer {order.user.id}: {order.status}")

