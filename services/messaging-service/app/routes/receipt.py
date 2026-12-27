
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from app.core.auth import get_current_user
from app.models.message import Message, MessageReceipt, ConversationMember
from app.schemas.receipt import MessageReceiptRead


router = APIRouter(
    prefix="/receipts",
    tags=["Message Receipts"]
)


@router.post(
    "/{message_id}/delivered",
    response_model=MessageReceiptRead
)
def mark_message_delivered(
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

    if message.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Deleted messages cannot be marked as delivered."
        )

    if message.sender_id == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sender cannot mark their own message as delivered."
        )

    membership = db.query(ConversationMember).filter(
        ConversationMember.conversation_id == message.conversation_id,
        ConversationMember.user_id == user_id
    ).first()

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this conversation."
        )

    receipt = db.query(MessageReceipt).filter(
        MessageReceipt.message_id == message_id,
        MessageReceipt.user_id == user_id
    ).first()

    try:
        if receipt is None:
            receipt = MessageReceipt(
                message_id=message_id,
                user_id=user_id,
                delivered_at=datetime.now(timezone.utc)
            )
            db.add(receipt)
        elif receipt.delivered_at is None:
            receipt.delivered_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(receipt)

        return receipt

    except Exception:
        db.rollback()
        raise


@router.post(
    "/{message_id}/read",
    response_model=MessageReceiptRead
)
def mark_message_read(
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

    if message.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Deleted messages cannot be marked as read."
        )

    if message.sender_id == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sender cannot mark their own message as read."
        )

    membership = db.query(ConversationMember).filter(
        ConversationMember.conversation_id == message.conversation_id,
        ConversationMember.user_id == user_id
    ).first()

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this conversation."
        )

    receipt = db.query(MessageReceipt).filter(
        MessageReceipt.message_id == message_id,
        MessageReceipt.user_id == user_id
    ).first()

    try:
        now = datetime.now(timezone.utc)

        if receipt is None:
            receipt = MessageReceipt(
                message_id=message_id,
                user_id=user_id,
                delivered_at=now,
                read_at=now
            )
            db.add(receipt)
        elif receipt.read_at is None:
            if receipt.delivered_at is None:
                receipt.delivered_at = now

            receipt.read_at = now

        db.commit()
        db.refresh(receipt)

        return receipt

    except Exception:
        db.rollback()
        raise


@router.get(
    "/conversation/{conversation_id}",
    response_model=list[MessageReceiptRead]
)
def get_conversation_receipts(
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

    receipts = (
        db.query(MessageReceipt)
        .join(Message, Message.id == MessageReceipt.message_id)
        .filter(
            Message.conversation_id == conversation_id,
            Message.sender_id == user_id,
            Message.deleted_at.is_(None)
        )
        .order_by(Message.created_at.asc())
        .all()
    )

    return receipts
