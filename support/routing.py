from django.urls import re_path

from . import consumers 

# NOTE: The AdminQueueConsumer import was removed as the logic is consolidated 
# into AdminChatConsumer in your consumers.py file.


websocket_urlpatterns = [
re_path(r"ws/support/chat/$", consumers.SupportChatConsumer.as_asgi()),
re_path(r"ws/support/admin/$", consumers.AdminChatConsumer.as_asgi()), # You may adjust this URL later
re_path(r"ws/support/admin/queue/$", consumers.AdminChatConsumer.as_asgi()),
]