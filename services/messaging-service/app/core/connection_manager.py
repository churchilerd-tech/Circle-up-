
from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:

    def __init__(self):
        self.connections = defaultdict(
            lambda: defaultdict(set)
        )

    async def connect(
        self,
        websocket: WebSocket,
        conversation_id: int,
        user_id: int
    ):
        self.connections[conversation_id][user_id].add(websocket)

    def disconnect(
        self,
        websocket: WebSocket,
        conversation_id: int,
        user_id: int
    ):
        user_connections = self.connections.get(
            conversation_id, {}
        )

        user_connections.get(user_id, set()).discard(websocket)

        if not user_connections.get(user_id):
            user_connections.pop(user_id, None)

        if not user_connections:
            self.connections.pop(conversation_id, None)

    async def broadcast(
        self,
        conversation_id: int,
        data: dict
    ):
        for user_connections in self.connections.get(
            conversation_id, {}
        ).values():
            for websocket in list(user_connections):
                try:
                    await websocket.send_json(data)
                except Exception:
                    pass

    async def broadcast_user(
        self,
        conversation_id: int,
        user_id: int,
        data: dict
    ):
        user_connections = self.connections.get(
            conversation_id, {}
        ).get(user_id, set())

        for websocket in list(user_connections):
            try:
                await websocket.send_json(data)
            except Exception:
                pass


manager = ConnectionManager()
