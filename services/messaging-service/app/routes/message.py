
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from database import get_db
from app.core.auth import get_current_user
from app.models.message import Message, ConversationMember
from app.schemas.message import MessageRead, MessageCreate, MessageUpdate

router = APIRouter(
    prefix="/messages",
    tags=["Messages"]
)


@router.get(
    "/conversation/{conversation_id}",
    response_model=list[MessageRead]
)
def get_conversation_messages(
    conversation_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    user_id = current_user["user_id"]

    membership = db.query(ConversationMember).filter(
        ConversationMember.conversation_id == conversation_id,
        ConversationMember.user_id == user_id
    ).first()

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this conversation."
        )

    messages = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc(), Message.id.asc())
        .all()
    )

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
            "deleted_at": message.deleted_at
        }
        for message in messages
    ]


@router.post(
    "",
    response_model=MessageRead,
    status_code=status.HTTP_201_CREATED
)
def send_message(
    payload: MessageCreate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    sender_id = current_user["user_id"]

    membership = db.query(ConversationMember).filter(
        ConversationMember.conversation_id == payload.conversation_id,
        ConversationMember.user_id == sender_id
    ).first()

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this conversation."
        )

    message = Message(
        conversation_id=payload.conversation_id,
        sender_id=sender_id,
        content=payload.content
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
    db: Session = Depends(get_db)
):
    user_id = current_user["user_id"]

    message = db.query(Message).filter(
        Message.id == message_id
    ).first()

    if message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found."
        )

    membership = db.query(ConversationMember).filter(
        ConversationMember.conversation_id == message.conversation_id,
        ConversationMember.user_id == user_id
    ).first()

    if membership is None or message.sender_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only edit your own messages."
        )

    if message.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Deleted messages cannot be edited."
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


@router.delete("/{message_id}", response_model=MessageRead)
def delete_message(
    message_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    user_id = current_user["user_id"]

    message = db.query(Message).filter(
        Message.id == message_id
    ).first()

    if message is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found."
        )

    membership = db.query(ConversationMember).filter(
        ConversationMember.conversation_id == message.conversation_id,
        ConversationMember.user_id == user_id
    ).first()

    if membership is None or message.sender_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own messages."
        )

    if message.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message is already deleted."
        )

    message.deleted_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(message)
        return message

    except Exception:
        db.rollback()
        raise
