from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session, aliased
from sqlalchemy import and_, func, or_

from database import get_db

from app.models.message import (
    Conversation,
    ConversationMember,
    Message,
    MessageReceipt
)

from app.schemas.conversation import (
    PrivateConversationCreate,
    GroupConversationCreate,
    ConversationRead,
    ConversationInboxRead
)
from fastapi import APIRouter, Depends, HTTPException, status, Response
router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"]
)


# Find an existing private conversation or create a new one
@router.post(
    "/private",
    response_model=ConversationRead,
    status_code=status.HTTP_201_CREATED
)
def create_private_conversation(
    payload: PrivateConversationCreate,
    db: Session = Depends(get_db),
    response: Response = None
):
    if payload.creator_id == payload.participant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot create a conversation with yourself."
        )

    creator_member = aliased(ConversationMember)
    participant_member = aliased(ConversationMember)

    try:
        conversation = (
            db.query(Conversation)
            .join(
                creator_member,
                Conversation.id == creator_member.conversation_id
            )
            .join(
                participant_member,
                Conversation.id == participant_member.conversation_id
            )
            .filter(
                Conversation.conversation_type == "private",
                creator_member.user_id == payload.creator_id,
                participant_member.user_id == payload.participant_id
            )
            .order_by(Conversation.created_at.asc())
            .first()
        )

        if conversation:
            response.status_code = status.HTTP_200_OK
            return conversation

        conversation = Conversation(
            conversation_type="private"
        )

        db.add(conversation)
        db.flush()

        members = [
            ConversationMember(
                conversation_id=conversation.id,
                user_id=payload.creator_id
            ),
            ConversationMember(
                conversation_id=conversation.id,
                user_id=payload.participant_id
            )
        ]

        db.add_all(members)
        db.commit()
        db.refresh(conversation)

        return conversation

    except Exception:
        db.rollback()
        raise

# Find an existing group conversation or create a new one
@router.post(
    "/group",
    response_model=ConversationRead,
    status_code=status.HTTP_201_CREATED
)
def create_group_conversation(
    payload: GroupConversationCreate,
    db: Session = Depends(get_db),
    response: Response = None
):
    member_ids = list(set(payload.member_ids))

    if payload.creator_id not in member_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Creator must be a group member."
        )

    if len(member_ids) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A group conversation requires at least two members."
        )

    try:
        conversation = (
            db.query(Conversation)
            .filter(
                Conversation.conversation_type == "group",
                Conversation.group_id == payload.group_id
            )
            .first()
        )

        if conversation:
            response.status_code = status.HTTP_200_OK

            existing_members = {
                member.user_id
                for member in db.query(ConversationMember)
                .filter(
                    ConversationMember.conversation_id == conversation.id
                )
                .all()
            }

            new_members = [
                ConversationMember(
                    conversation_id=conversation.id,
                    user_id=user_id
                )
                for user_id in member_ids
                if user_id not in existing_members
            ]

            if new_members:
                db.add_all(new_members)
                db.commit()

            return conversation

        conversation = Conversation(
            conversation_type="group",
            group_id=payload.group_id
        )

        db.add(conversation)
        db.flush()

        members = [
            ConversationMember(
                conversation_id=conversation.id,
                user_id=user_id
            )
            for user_id in member_ids
        ]

        db.add_all(members)
        db.commit()
        db.refresh(conversation)

        return conversation

    except Exception:
        db.rollback()
        raise
# Get all conversations belonging to a user
@router.get("/user/{user_id}", response_model=list[ConversationRead])
def get_user_conversations(
    user_id: int,
    db: Session = Depends(get_db)
):
    conversations = (
        db.query(Conversation)
        .join(
            ConversationMember,
            Conversation.id == ConversationMember.conversation_id
        )
        .filter(ConversationMember.user_id == user_id)
        .order_by(Conversation.created_at.desc())
        .all()
    )

    return conversations
# Get inbox with latest messages and unread counts
@router.get(
    "/inbox/{user_id}",
    response_model=list[ConversationInboxRead]
)
def get_user_inbox(
    user_id: int,
    db: Session = Depends(get_db)
):
    memberships = (
        db.query(Conversation, ConversationMember)
        .join(
            ConversationMember,
            Conversation.id == ConversationMember.conversation_id
        )
        .filter(ConversationMember.user_id == user_id)
        .all()
    )

    inbox = []

    for conversation, membership in memberships:

        latest_message = (
            db.query(Message)
            .filter(Message.conversation_id == conversation.id)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .first()
        )

        participant_id = None

        if conversation.conversation_type == "private":
            participant_id = (
                db.query(ConversationMember.user_id)
                .filter(
                    ConversationMember.conversation_id == conversation.id,
                    ConversationMember.user_id != user_id
                )
                .scalar()
            )

        unread_count = (
            db.query(func.count(Message.id))
            .outerjoin(
                MessageReceipt,
                and_(
                    MessageReceipt.message_id == Message.id,
                    MessageReceipt.user_id == user_id
                )
            )
            .filter(
                Message.conversation_id == conversation.id,
                Message.sender_id != user_id,
                Message.deleted_at.is_(None),
                Message.created_at >= membership.joined_at,
                or_(
                    MessageReceipt.id.is_(None),
                    MessageReceipt.read_at.is_(None)
                )
            )
            .scalar()
        )

        inbox.append({
            "id": conversation.id,
            "conversation_type": conversation.conversation_type,
            "group_id": conversation.group_id,
            "participant_id": participant_id,
            "last_message": (
                "This message was deleted."
                if latest_message and latest_message.deleted_at is not None
                else latest_message.content if latest_message else None
            ),
            "last_message_sender_id": (
                latest_message.sender_id if latest_message else None
            ),
            "last_message_at": (
                latest_message.created_at if latest_message else None
            ),
            "unread_count": unread_count or 0
        })

    inbox.sort(
        key=lambda item: item["last_message_at"] or
        next(
            c.created_at
            for c, m in memberships
            if c.id == item["id"]
        ),
        reverse=True
    )

    return inbox