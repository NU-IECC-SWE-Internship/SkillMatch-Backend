import json
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from .models import Meeting

@database_sync_to_async
def get_meeting_participant_info(meeting_id, user_id):
    try:
        meeting = Meeting.objects.select_related('request__sender', 'request__receiver').get(pk=meeting_id)
        if meeting.status == 'CANCELLED':
            return None, "Meeting is cancelled"
        sender = meeting.request.sender
        receiver = meeting.request.receiver
        if user_id not in (sender.id, receiver.id):
            return None, "User is not a participant in this meeting"
        partner = receiver if user_id == sender.id else sender
        return {
            "meeting_id": meeting.id,
            "user_id": user_id,
            "partner_id": partner.id,
            "partner_username": partner.username,
        }, None
    except Meeting.DoesNotExist:
        return None, "Meeting not found"
    except Exception as e:
        return None, str(e)


class VideoMeetingConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        user = self.scope.get('user')
        if not user or not user.is_authenticated:
            await self.close(code=4401)
            return

        self.meeting_id = self.scope['url_route']['kwargs'].get('meeting_id')
        if not self.meeting_id:
            await self.close(code=4400)
            return

        info, error = await get_meeting_participant_info(self.meeting_id, user.id)
        if error or not info:
            await self.close(code=4403)
            return

        self.user_info = info
        self.room_group_name = f"meeting_video_{self.meeting_id}"

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()

        # Notify the room that this user joined
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "signal.message",
                "sender_channel_name": self.channel_name,
                "payload": {
                    "type": "user-joined",
                    "userId": user.id,
                    "username": user.username,
                }
            }
        )

    async def disconnect(self, close_code):
        if hasattr(self, 'room_group_name'):
            user = self.scope.get('user')
            # Notify peer that this user left
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "signal.message",
                    "sender_channel_name": self.channel_name,
                    "payload": {
                        "type": "user-left",
                        "userId": user.id if user and user.is_authenticated else None,
                        "username": user.username if user and user.is_authenticated else None,
                    }
                }
            )
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            return

        user = self.scope.get('user')
        # Attach sender information
        data['senderId'] = user.id if user and user.is_authenticated else None

        # Relay to the other peer in the room
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "signal.message",
                "sender_channel_name": self.channel_name,
                "payload": data,
            }
        )

    async def signal_message(self, event):
        # Do not send the message back to the sender
        if event["sender_channel_name"] != self.channel_name:
            await self.send(text_data=json.dumps(event["payload"]))

