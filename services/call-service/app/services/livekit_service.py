import uuid

from livekit import api

from app.core.config import settings


def validate_livekit_config():
    """Check whether the required LiveKit credentials are configured."""

    if not settings.LIVEKIT_URL:
        raise ValueError("LIVEKIT_URL is not configured")

    if not settings.LIVEKIT_API_KEY:
        raise ValueError("LIVEKIT_API_KEY is not configured")

    if not settings.LIVEKIT_API_SECRET:
        raise ValueError("LIVEKIT_API_SECRET is not configured")


def generate_room_name():
    """Generate a unique room name for each call."""

    return f"circleup-call-{uuid.uuid4().hex}"


def generate_access_token(user_id: str, room_name: str) -> str:
    """Generate a LiveKit access token for a call participant."""

    validate_livekit_config()

    if not user_id or not user_id.strip():
        raise ValueError("User ID cannot be empty")

    if not room_name or not room_name.strip():
        raise ValueError("Room name cannot be empty")

    token = api.AccessToken(
        settings.LIVEKIT_API_KEY,
        settings.LIVEKIT_API_SECRET
    )

    token.with_identity(user_id)
    token.with_name(user_id)

    token.with_grants(
        api.VideoGrants(
            room_join=True,
            room=room_name,
            can_publish=True,
            can_subscribe=True,
            can_publish_data=True
        )
    )

    return token.to_jwt()


async def create_livekit_room(
    room_name: str,
    max_participants: int = 10
):
    """Create a room in LiveKit."""

    validate_livekit_config()

    if not room_name or not room_name.strip():
        raise ValueError("Room name cannot be empty")

    if max_participants < 1:
        raise ValueError("Maximum participants must be at least 1")

    client = api.LiveKitAPI(
        settings.LIVEKIT_URL,
        settings.LIVEKIT_API_KEY,
        settings.LIVEKIT_API_SECRET
    )

    try:
        room = await client.room.create_room(
            api.CreateRoomRequest(
                name=room_name,
                empty_timeout=300,
                max_participants=max_participants
            )
        )

        return room

    finally:
        await client.aclose()


async def list_livekit_rooms():
    """Retrieve active LiveKit rooms."""

    validate_livekit_config()

    client = api.LiveKitAPI(
        settings.LIVEKIT_URL,
        settings.LIVEKIT_API_KEY,
        settings.LIVEKIT_API_SECRET
    )

    try:
        response = await client.room.list_rooms(
            api.ListRoomsRequest()
        )

        return response.rooms

    finally:
        await client.aclose()


async def delete_livekit_room(room_name: str):
    """Delete a LiveKit room."""

    validate_livekit_config()

    if not room_name or not room_name.strip():
        raise ValueError("Room name cannot be empty")

    client = api.LiveKitAPI(
        settings.LIVEKIT_URL,
        settings.LIVEKIT_API_KEY,
        settings.LIVEKIT_API_SECRET
    )

    try:
        response = await client.room.delete_room(
            api.DeleteRoomRequest(
                room=room_name
            )
        )

        return response

    finally:
        await client.aclose()