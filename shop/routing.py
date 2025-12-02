from django.urls import re_path
from . import consumers
from .consumers import SupportOrdersConsumer, AdminNotificationConsumer

websocket_urlpatterns = [
    re_path(r"^ws/rider/(?P<rider_id>\d+)/$", 
            consumers.RiderNotificationConsumer.as_asgi()),

    re_path(r"^ws/order/(?P<order_id>\d+)/$", 
            consumers.CustomerNotificationConsumer.as_asgi()),

    re_path(r"^ws/support-orders/$", 
            consumers.SupportOrdersConsumer.as_asgi()),

    # ⭐ ADMIN NOTIFICATIONS
    re_path(r"^ws/admin/notifications/$", 
            AdminNotificationConsumer.as_asgi()),
]
