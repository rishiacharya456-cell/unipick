import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack

import shop.routing   # ✔ use your shop routing
import support.routing  # ✔ keep if you have support app routing

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pickuni_backend.settings')

django_asgi_app = get_asgi_application()

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter(
            shop.routing.websocket_urlpatterns +
            support.routing.websocket_urlpatterns
        )
    ),
})
