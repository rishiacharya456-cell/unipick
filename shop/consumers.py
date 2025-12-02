# rider/consumers.py
import json
from channels.generic.websocket import AsyncWebsocketConsumer

class RiderNotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.rider_id = self.scope["url_route"]["kwargs"]["rider_id"]
        self.group_name = f"rider_{self.rider_id}"  # ✅ same name as in utils.py

        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )

        await self.accept()
        await self.send(text_data=json.dumps({
            "message": "🔗 Connected to rider WebSocket"
        }))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )

    async def rider_notification(self, event):  # ✅ must match "type"
        message = event["message"]
        await self.send(text_data=json.dumps({
            "message": message
        }))
 # shop/consumers.py
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import sync_to_async
from .models import CustomerNotification, Order

class CustomerNotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.order_id = self.scope['url_route']['kwargs']['order_id']
        self.group_name = f"order_{self.order_id}"

        # join group
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

        print(f"📡 [consumer] Connected to group: {self.group_name}")

        # optional initial message to front-end
        await self.send(text_data=json.dumps({
            "message": f"🟢 Connected to live updates for order #{self.order_id}"
        }))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)
        print(f"❌ [consumer] Disconnected from group: {self.group_name}")

    # helper to save notification
    @sync_to_async
    def save_notification(self, order_id, message):
        try:
            order = Order.objects.get(id=order_id)
            CustomerNotification.objects.create(
                user=order.user,
                order=order,
                message=message
            )
            print(f"💾 Saved notification to DB for order #{order_id}")
        except Order.DoesNotExist:
            print(f"⚠️ Order #{order_id} not found, cannot save notification")

    # event handler name must match notify_customer's "type"
    async def send_notification(self, event):
        message = event.get("message", "")
        print(f"📨 [consumer] Sending to frontend: {message}")

        # ✅ Send real-time message
        await self.send(text_data=json.dumps({
            "message": message
        }))

        # ✅ Save to database for persistence
        await self.save_notification(self.order_id, message)
        
    # shop/consumers.py
import json
from channels.generic.websocket import AsyncWebsocketConsumer

class SupportOrdersConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.group_name = "support_orders"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        # optional welcome message
        await self.send(text_data=json.dumps({
            "message": "connected",
            "info": "Support orders websocket connected"
        }))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    # handler name must match the "type" sent to group
    async def order_status_update(self, event):
        # event expected keys: order_id, status, updated_at
        await self.send(text_data=json.dumps({
            "order_id": event.get("order_id"),
            "status": event.get("status"),
            "updated_at": event.get("updated_at"),
        }))
    import json
from channels.generic.websocket import AsyncWebsocketConsumer


class AdminNotificationConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        await self.channel_layer.group_add("admin_notifications", self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard("admin_notifications", self.channel_name)

    # -----------------------------------------------------
    # 1) MAIN DASHBOARD LIVE STATISTICS
    # -----------------------------------------------------
    async def send_admin_stats(self, event):
        await self.send(text_data=json.dumps({
            "type": "admin_stats_update",
            "today_orders": event["today_orders"],
            "assigned_today": event["assigned_today"],
            "not_assigned": event["not_assigned"],
            "pending": event["pending"],
            "total_assigned": event["total_assigned"],
        }))

    # -----------------------------------------------------
    # 2) LIVE ADMIN NOTIFICATIONS
    # -----------------------------------------------------
    async def send_admin_notification(self, event):
        await self.send(text_data=json.dumps({
            "type": "send_admin_notification",
            "title": event["title"],
            "message": event["message"],
            "order_id": event.get("order_id"),
        }))

    # -----------------------------------------------------
    # 3) RIDER PERFORMANCE LIVE PANEL
    # -----------------------------------------------------
    async def send_rider_stats(self, event):
        await self.send(text_data=json.dumps({
            "type": "rider_stats_update",
            "total": event["total"],
            "active": event["active"],
            "delayed": event["delayed"],
            "completed": event["completed"],
            "top_rider": event["top_rider"],
        }))

    # -----------------------------------------------------
    # 4) LOW STOCK LIVE ALERTS
    # -----------------------------------------------------
    async def send_low_stock(self, event):
        await self.send(text_data=json.dumps({
            "type": "low_stock_update",
            "items": event["items"],   # list of low-stock products
        }))

    # -----------------------------------------------------
    # 5) CANCELLATION REASONS CHART LIVE UPDATE
    # -----------------------------------------------------
    async def send_cancel_chart(self, event):
        await self.send(text_data=json.dumps({
            "type": "cancel_chart_update",
            "chart": event["chart"],  # { reason: count }
        }))

    # -----------------------------------------------------
    # 6) REFUND LIVE STATUS PANEL
    # -----------------------------------------------------
    async def send_refund_update(self, event):
        await self.send(text_data=json.dumps({
            "type": "refund_update",
            "refunds": event["refunds"],  # list of refunds
        }))
