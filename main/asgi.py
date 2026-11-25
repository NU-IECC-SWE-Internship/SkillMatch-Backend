"""
ASGI config for main project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.1/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'main.settings')

# Load Django first so the app registry is ready before importing consumers.
django_asgi_app = get_asgi_application()

from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from chating.auth import JwtAuthMiddleware
from chating.routing import websocket_urlpatterns as chat_websocket_urlpatterns
from skillmatch.routing import websocket_urlpatterns as notification_websocket_urlpatterns
from meetings.routing import websocket_urlpatterns as meeting_websocket_urlpatterns

websocket_urlpatterns = (
    chat_websocket_urlpatterns
    + notification_websocket_urlpatterns
    + meeting_websocket_urlpatterns
)

application = ProtocolTypeRouter({
    'http': django_asgi_app,
    'websocket': AllowedHostsOriginValidator(
        JwtAuthMiddleware(URLRouter(websocket_urlpatterns))
    ),
})
