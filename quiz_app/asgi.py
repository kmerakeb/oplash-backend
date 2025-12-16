# quiz_app/asgi.py
"""
ASGI config for quiz_app project.
"""

import os
from django.core.asgi import get_asgi_application

# Set Django settings BEFORE any imports
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "quiz_app.settings")

# Initialize Django ASGI application early to ensure AppRegistry is populated
django_asgi_app = get_asgi_application()

# NOW import Channels (after Django is initialized)
try:
    from channels.routing import ProtocolTypeRouter, URLRouter
    from channels.auth import AuthMiddlewareStack
    
    # Import routing AFTER Django is set up
    from quiz_core.routing import websocket_urlpatterns
    
    application = ProtocolTypeRouter({
        "http": django_asgi_app,
        "websocket": AuthMiddlewareStack(
            URLRouter(websocket_urlpatterns)
        ),
    })
except ImportError as e:
    print(f"Channels not properly configured: {e}")
    application = django_asgi_app