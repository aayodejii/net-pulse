import json
from channels.generic.websocket import AsyncWebsocketConsumer


class TrafficConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.channel_layer.group_add("traffic", self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard("traffic", self.channel_name)

    async def traffic_update(self, event):
        await self.send(text_data=json.dumps(event['data']))
