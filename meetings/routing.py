from django.urls import re_path
from .consumers import VideoMeetingConsumer

websocket_urlpatterns = [
    re_path(r"^ws/meetings/(?P<meeting_id>\d+)/?$", VideoMeetingConsumer.as_asgi()),
]

