
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session, aliased
from sqlalchemy import and_, func, or_

from database import get_db
from app.core.auth import get_current_user
from app.core.connection_manager import manager

from app.models.message import (
    Conversation,
    ConversationMember,
    Message,
    MessageReceipt,
    MessageDeletion,
)

from app.schemas.conversation import (
    PrivateConversationCreate,
    GroupConversationCreate,
    ConversationRead,
    ConversationInboxRead,
)

router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"]
)


@router.post(
    "/private",
    response_model=ConversationRead,
    status_code=status.HTTP_201_CREATED
)
def create_private_conversation(
    payload: PrivateConversationCreate,
    response: Response,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    creator_id = current_user["user_id"]
    participant_id = payload.participant_id

    if creator_id == participant_id:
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
                creator_member.user_id == creator_id,
                participant_member.user_id == participant_id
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

        db.add_all([
            ConversationMember(
                conversation_id=conversation.id,
                user_id=creator_id
            ),
            ConversationMember(
                conversation_id=conversation.id,
                user_id=participant_id
            )
        ])

        db.commit()
        db.refresh(conversation)

        return conversation

    except Exception:
        db.rollback()
        raise


@router.post(
    "/group",
    response_model=ConversationRead,
    status_code=status.HTTP_201_CREATED
)
def create_group_conversation(
    payload: GroupConversationCreate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    creator_id = current_user["user_id"]

    member_ids = set(payload.member_ids)
    member_ids.add(creator_id)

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
            existing_member = db.query(ConversationMember).filter(
                ConversationMember.conversation_id == conversation.id,
                ConversationMember.user_id == creator_id
            ).first()

            if not existing_member:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You are not a member of this conversation."
                )

            return conversation

        conversation = Conversation(
            conversation_type="group",
            group_id=payload.group_id
        )

        db.add(conversation)
        db.flush()

        db.add_all([
            ConversationMember(
                conversation_id=conversation.id,
                user_id=user_id
            )
            for user_id in member_ids
        ])

        db.commit()
        db.refresh(conversation)

        return conversation

    except Exception:
        db.rollback()
        raise


@router.get(
    "/user/{user_id}",
    response_model=list[ConversationRead]
)
def get_user_conversations(
    user_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if user_id != current_user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot access another user's conversations."
        )

    memberships = (
        db.query(Conversation, ConversationMember)
        .join(
            ConversationMember,
            Conversation.id == ConversationMember.conversation_id
        )
        .filter(
            ConversationMember.user_id == user_id
        )
        .all()
    )

    visible_conversations = []

    for conversation, membership in memberships:

        if membership.hidden_at is None:
            visible_conversations.append(conversation)
            continue

        new_message_exists = db.query(Message.id).filter(
            Message.conversation_id == conversation.id,
            Message.created_at > membership.hidden_at,
            Message.deleted_at.is_(None),
            ~db.query(MessageDeletion).filter(
                MessageDeletion.message_id == Message.id,
                MessageDeletion.user_id == user_id,
            ).exists(),
        ).first()

        if new_message_exists:
            visible_conversations.append(conversation)

    visible_conversations.sort(
        key=lambda conversation: conversation.created_at,
        reverse=True
    )

    return visible_conversations


@router.get(
    "/inbox/{user_id}",
    response_model=list[ConversationInboxRead]
)
def get_user_inbox(
    user_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    authenticated_user_id = current_user["user_id"]

    if user_id != authenticated_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot access another user's inbox."
        )

    memberships = (
        db.query(Conversation, ConversationMember)
        .join(
            ConversationMember,
            Conversation.id == ConversationMember.conversation_id
        )
        .filter(
            ConversationMember.user_id == authenticated_user_id
        )
        .all()
    )

    inbox = []

    for conversation, membership in memberships:

        latest_message_query = db.query(Message).filter(
            Message.conversation_id == conversation.id,
            ~db.query(MessageDeletion).filter(
                MessageDeletion.message_id == Message.id,
                MessageDeletion.user_id == authenticated_user_id,
            ).exists(),
        )

        if membership.cleared_at is not None:
            latest_message_query = latest_message_query.filter(
                Message.created_at > membership.cleared_at
            )

        if membership.hidden_at is not None:
            latest_message_query = latest_message_query.filter(
                Message.created_at > membership.hidden_at
            )

        latest_message = latest_message_query.order_by(
            Message.created_at.desc(),
            Message.id.desc()
        ).first()

        if membership.hidden_at is not None and latest_message is None:
            continue

        participant_id = None

        if conversation.conversation_type == "private":
            participant_id = (
                db.query(ConversationMember.user_id)
                .filter(
                    ConversationMember.conversation_id == conversation.id,
                    ConversationMember.user_id != authenticated_user_id
                )
                .scalar()
            )

        unread_query = (
            db.query(func.count(Message.id))
            .outerjoin(
                MessageReceipt,
                and_(
                    MessageReceipt.message_id == Message.id,
                    MessageReceipt.user_id == authenticated_user_id
                )
            )
            .filter(
                Message.conversation_id == conversation.id,
                Message.sender_id != authenticated_user_id,
                Message.deleted_at.is_(None),
                Message.created_at >= membership.joined_at,
                ~db.query(MessageDeletion).filter(
                    MessageDeletion.message_id == Message.id,
                    MessageDeletion.user_id == authenticated_user_id,
                ).exists(),
                or_(
                    MessageReceipt.id.is_(None),
                    MessageReceipt.read_at.is_(None)
                )
            )
        )

        if membership.cleared_at is not None:
            unread_query = unread_query.filter(
                Message.created_at > membership.cleared_at
            )

        if membership.hidden_at is not None:
            unread_query = unread_query.filter(
                Message.created_at > membership.hidden_at
            )

        unread_count = unread_query.scalar()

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
        key=lambda item: item["last_message_at"] or next(
            c.created_at
            for c, m in memberships
            if c.id == item["id"]
        ),
        reverse=True
    )

    return inbox


@router.post("/{conversation_id}/clear")
async def clear_chat(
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

    try:
        membership.cleared_at = datetime.now(timezone.utc)
        db.commit()

        await manager.broadcast_user(
            conversation_id,
            user_id,
            {
                "type": "chat_cleared",
                "conversation_id": conversation_id,
            },
        )

        return {"detail": "Chat cleared successfully."}

    except Exception:
        db.rollback()
        raise


@router.delete("/{conversation_id}")
async def delete_chat(
    conversation_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_id = current_user["user_id"]

    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()

    if conversation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )

    if conversation.conversation_type != "private":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Delete Chat is only available for personal conversations.",
        )

    membership = db.query(ConversationMember).filter(
        ConversationMember.conversation_id == conversation_id,
        ConversationMember.user_id == user_id,
    ).first()

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this conversation.",
        )

    try:
        membership.hidden_at = datetime.now(timezone.utc)
        db.commit()

        await manager.broadcast_user(
            conversation_id,
            user_id,
            {
                "type": "chat_deleted",
                "conversation_id": conversation_id,
            },
        )

        return {"detail": "Chat deleted successfully."}

    except Exception:
        db.rollback()
        raise
