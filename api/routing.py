from django.urls import path
from .consumers import PalletConsumer

websocket_urlpatterns = [
    path('ws/pallets/', PalletConsumer.as_asgi()),
]