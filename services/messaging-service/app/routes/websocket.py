from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.concurrency import run_in_threadpool

from database import SessionLocal
from app.core.auth import decode_access_token
from app.core.connection_manager import manager
from app.models.message import Message, MessageReceipt, ConversationMember


router = APIRouter(tags=["WebSocket"])


def verify_membership(conversation_id: int, user_id: int) -> bool:
    db = SessionLocal()
    try:
        return (
            db.query(ConversationMember)
            .filter(
                ConversationMember.conversation_id == conversation_id,
                ConversationMember.user_id == user_id
            )
            .first()
        ) is not None
    finally:
        db.close()


def save_message(conversation_id: int, user_id: int, content: str):
    db = SessionLocal()
    try:
        if not verify_membership(conversation_id, user_id):
            raise PermissionError("You are not a conversation member.")

        message = Message(
            conversation_id=conversation_id,
            sender_id=user_id,
            content=content
        )

        db.add(message)
        db.commit()
        db.refresh(message)

        return {
            "id": message.id,
            "conversation_id": message.conversation_id,
            "sender_id": message.sender_id,
            "content": message.content,
            "message_type": message.message_type,
            "created_at": message.created_at.isoformat()
        }

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def update_receipt(
    conversation_id: int,
    message_id: int,
    user_id: int,
    receipt_type: str
):
    db = SessionLocal()

    try:
        membership = (
            db.query(ConversationMember)
            .filter(
                ConversationMember.conversation_id == conversation_id,
                ConversationMember.user_id == user_id
            )
            .first()
        )

        if membership is None:
            raise PermissionError("You are not a conversation member.")

        message = (
            db.query(Message)
            .filter(
                Message.id == message_id,
                Message.conversation_id == conversation_id
            )
            .first()
        )

        if message is None:
            raise LookupError("Message not found.")

        if message.deleted_at is not None:
            raise ValueError("Deleted messages cannot receive receipts.")

        if message.sender_id == user_id:
            raise PermissionError("Sender cannot acknowledge their own message.")

        receipt = (
            db.query(MessageReceipt)
            .filter(
                MessageReceipt.message_id == message_id,
                MessageReceipt.user_id == user_id
            )
            .first()
        )

        now = datetime.now(timezone.utc)

        if receipt is None:
            receipt = MessageReceipt(
                message_id=message_id,
                user_id=user_id,
                delivered_at=now,
                read_at=now if receipt_type == "read" else None
            )
            db.add(receipt)

        elif receipt_type == "delivered":
            if receipt.delivered_at is None:
                receipt.delivered_at = now

        elif receipt_type == "read":
            if receipt.delivered_at is None:
                receipt.delivered_at = now

            if receipt.read_at is None:
                receipt.read_at = now

        db.commit()
        db.refresh(receipt)

        return {
            "id": receipt.id,
            "message_id": receipt.message_id,
            "user_id": receipt.user_id,
            "delivered_at": (
                receipt.delivered_at.isoformat()
                if receipt.delivered_at else None
            ),
            "read_at": (
                receipt.read_at.isoformat()
                if receipt.read_at else None
            )
        }

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@router.websocket("/ws/{conversation_id}")
async def conversation_websocket(
    websocket: WebSocket,
    conversation_id: int
):
    await websocket.accept()

    try:
        auth_data = await websocket.receive_json()

        if (
            not isinstance(auth_data, dict)
            or auth_data.get("type") != "auth"
            or not isinstance(auth_data.get("token"), str)
        ):
            await websocket.close(code=1008)
            return

        user = decode_access_token(auth_data["token"])
        user_id = user["user_id"]

    except (ValueError, WebSocketDisconnect):
        await websocket.close(code=1008)
        return

    is_member = await run_in_threadpool(
        verify_membership,
        conversation_id,
        user_id
    )

    if not is_member:
        await websocket.close(code=1008)
        return

    await manager.connect(websocket, conversation_id, user_id)

    await websocket.send_json({
        "type": "connected",
        "conversation_id": conversation_id,
        "user_id": user_id
    })

    try:
        while True:
            data = await websocket.receive_json()

            if not isinstance(data, dict):
                await websocket.send_json({
                    "type": "error",
                    "detail": "Invalid event format."
                })
                continue

            event_type = data.get("type")

            try:
                if event_type == "message":
                    content = data.get("content")

                    if not isinstance(content, str) or not content.strip():
                        raise ValueError("Message content cannot be empty.")

                    message_data = await run_in_threadpool(
                        save_message,
                        conversation_id,
                        user_id,
                        content.strip()
                    )

                    await manager.broadcast(conversation_id, {
                        "type": "message",
                        "conversation_id": conversation_id,
                        "message": message_data
                    })

                elif event_type in ("delivered", "read"):
                    message_id = data.get("message_id")

                    if (
                        isinstance(message_id, bool)
                        or not isinstance(message_id, int)
                        or message_id <= 0
                    ):
                        raise ValueError("Invalid message ID.")

                    receipt_data = await run_in_threadpool(
                        update_receipt,
                        conversation_id,
                        message_id,
                        user_id,
                        event_type
                    )

                    await manager.broadcast(conversation_id, {
                        "type": "receipt_updated",
                        "conversation_id": conversation_id,
                        "receipt": receipt_data
                    })

                else:
                    raise ValueError("Unsupported WebSocket event.")

            except (ValueError, PermissionError, LookupError) as exc:
                await websocket.send_json({
                    "type": "error",
                    "detail": str(exc)
                })

    except WebSocketDisconnect:
        pass

    finally:
        manager.disconnect(websocket, conversation_id, user_id)
