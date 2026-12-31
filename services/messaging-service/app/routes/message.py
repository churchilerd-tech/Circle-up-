
from datetime import datetime, timezone

import grpc
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from app.core.auth import get_current_user
from app.core.connection_manager import manager
from app.core.grpc_clients import check_group_membership
from proto.group import group_pb2
from app.models.message import (
    Message,
    MessageDeletion,
    Conversation,
    ConversationMember,
)
from app.schemas.message import MessageRead, MessageCreate, MessageUpdate

router = APIRouter(prefix="/messages", tags=["Messages"])


@router.get(
    "/conversation/{conversation_id}",
    response_model=list[MessageRead],
)
def get_conversation_messages(
    conversation_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = current_user["user_id"]

    membership = db.query(ConversationMember).filter(
        ConversationMember.conversation_id == conversation_id,
        ConversationMember.user_id == user_id,
    ).first()

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this conversation.",
        )

    query = db.query(Message).filter(
        Message.conversation_id == conversation_id,
        ~db.query(MessageDeletion).filter(
            MessageDeletion.message_id == Message.id,
            MessageDeletion.user_id == user_id,
        ).exists(),
    )

    if membership.cleared_at is not None:
        query = query.filter(
            Message.created_at > membership.cleared_at
        )

    if membership.hidden_at is not None:
        query = query.filter(
            Message.created_at > membership.hidden_at
        )

    messages = query.order_by(
        Message.created_at.asc(),
        Message.id.asc(),
    ).all()

    return [
        {
            "id": message.id,
            "conversation_id": message.conversation_id,
            "sender_id": message.sender_id,
            "content": (
                "This message was deleted."
                if message.deleted_at is not None
                else message.content
            ),
            "message_type": message.message_type,
            "created_at": message.created_at,
            "edited_at": message.edited_at,
            "deleted_at": message.deleted_at,
        }
        for message in messages
    ]


@router.post(
    "",
    response_model=MessageRead,
    status_code=status.HTTP_201_CREATED,
)
def send_message(
    payload: MessageCreate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sender_id = current_user["user_id"]

    membership = db.query(ConversationMember).filter(
        ConversationMember.conversation_id == payload.conversation_id,
        ConversationMember.user_id == sender_id,
    ).first()

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this conversation.",
        )

    message = Message(
        conversation_id=payload.conversation_id,
        sender_id=sender_id,
        content=payload.content,
    )

    try:
        db.add(message)
        db.commit()
        db.refresh(message)
        return message
    except Exception:
        db.rollback()
        raise


@router.put("/{message_id}", response_model=MessageRead)
def edit_message(
    message_id: int,
    payload: MessageUpdate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = current_user["user_id"]

    message = db.query(Message).filter(
        Message.id == message_id
    ).first()

    if message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found.",
        )

    membership = db.query(ConversationMember).filter(
        ConversationMember.conversation_id == message.conversation_id,
        ConversationMember.user_id == user_id,
    ).first()

    if membership is None or message.sender_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only edit your own messages.",
        )

    if message.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Deleted messages cannot be edited.",
        )

    message.content = payload.content
    message.edited_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(message)
        return message
    except Exception:
        db.rollback()
        raise


@router.delete("/{message_id}/me")
async def delete_message_for_me(
    message_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = current_user["user_id"]

    message = db.query(Message).filter(
        Message.id == message_id
    ).first()

    if message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found.",
        )

    membership = db.query(ConversationMember).filter(
        ConversationMember.conversation_id == message.conversation_id,
        ConversationMember.user_id == user_id,
    ).first()

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this conversation.",
        )

    if message.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message was already deleted for everyone.",
        )

    existing = db.query(MessageDeletion).filter(
        MessageDeletion.message_id == message_id,
        MessageDeletion.user_id == user_id,
    ).first()

    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message is already deleted for you.",
        )

    try:
        db.add(
            MessageDeletion(
                message_id=message_id,
                user_id=user_id,
            )
        )
        db.commit()

        await manager.broadcast_user(
            message.conversation_id,
            user_id,
            {
                "type": "message_deleted_for_me",
                "conversation_id": message.conversation_id,
                "message_id": message_id,
            },
        )

        return {"detail": "Message deleted for you."}

    except Exception:
        db.rollback()
        raise


@router.delete("/{message_id}/everyone", response_model=MessageRead)
@router.delete("/{message_id}", response_model=MessageRead)
async def delete_message_for_everyone(
    message_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = current_user["user_id"]

    message = db.query(Message).filter(
        Message.id == message_id
    ).first()

    if message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found.",
        )

    membership = db.query(ConversationMember).filter(
        ConversationMember.conversation_id == message.conversation_id,
        ConversationMember.user_id == user_id,
    ).first()

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this conversation.",
        )

    conversation = db.query(Conversation).filter(
        Conversation.id == message.conversation_id
    ).first()

    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )

    authorized = message.sender_id == user_id

    if not authorized and conversation.conversation_type == "group":
        try:
            group_membership = check_group_membership(
                conversation.group_id,
                user_id,
            )
            authorized = (
                group_membership.is_member
                and group_membership.role == group_pb2.OWNER
            )
        except grpc.RpcError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Unable to verify group ownership.",
            )

    if not authorized:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the sender or group owner can delete this message.",
        )

    if message.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message is already deleted.",
        )

    message.deleted_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(message)

        await manager.broadcast(
            message.conversation_id,
            {
                "type": "message_deleted_for_everyone",
                "conversation_id": message.conversation_id,
                "message_id": message_id,
            },
        )

        return {
            "id": message.id,
            "conversation_id": message.conversation_id,
            "sender_id": message.sender_id,
            "content": "This message was deleted.",
            "message_type": message.message_type,
            "created_at": message.created_at,
            "edited_at": message.edited_at,
            "deleted_at": message.deleted_at,
        }

    except Exception:
        db.rollback()
        raise
