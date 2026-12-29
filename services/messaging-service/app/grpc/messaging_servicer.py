from datetime import datetime, timezone
from sqlalchemy.exc import SQLAlchemyError

import grpc
from google.protobuf.timestamp_pb2 import Timestamp
from sqlalchemy import and_, func, or_
from sqlalchemy.orm import aliased

from database import SessionLocal

from app.core.auth import decode_access_token
from app.core.grpc_clients import (
    check_token_revocation,
    check_group_membership,
)

from app.models.message import (
    Conversation as ConversationModel,
    ConversationMember,
    Message as MessageModel,
    MessageReceipt as MessageReceiptModel,
)

from proto.messaging import messaging_pb2, messaging_pb2_grpc


# --------------------------------------------------
# Common helpers
# --------------------------------------------------

def _positive_id(value, field_name: str) -> int:
    if isinstance(value, bool):
        raise ValueError(f"Invalid {field_name}.")

    try:
        result = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"Invalid {field_name}.")

    if result <= 0:
        raise ValueError(f"Invalid {field_name}.")

    return result


def _copy_timestamp(target, field_name: str, value):
    if value is not None:
        timestamp = Timestamp()
        timestamp.FromDatetime(value)
        getattr(target, field_name).CopyFrom(timestamp)


def _conversation_response(conversation):
    response = messaging_pb2.Conversation(
        id=conversation.id,
        conversation_type=conversation.conversation_type,
    )

    if conversation.group_id is not None:
        response.group_id = conversation.group_id

    _copy_timestamp(response, "created_at", conversation.created_at)
    _copy_timestamp(response, "updated_at", conversation.updated_at)

    return response


def _message_response(message, show_deleted_placeholder=False):
    content = message.content

    if show_deleted_placeholder and message.deleted_at is not None:
        content = "This message was deleted."

    response = messaging_pb2.Message(
        id=message.id,
        conversation_id=message.conversation_id,
        sender_id=str(message.sender_id),
        content=content,
        message_type=message.message_type,
    )

    _copy_timestamp(response, "created_at", message.created_at)
    _copy_timestamp(response, "edited_at", message.edited_at)
    _copy_timestamp(response, "deleted_at", message.deleted_at)

    return response


def _receipt_response(receipt):
    response = messaging_pb2.MessageReceipt(
        id=receipt.id,
        message_id=receipt.message_id,
        user_id=str(receipt.user_id),
    )

    _copy_timestamp(response, "delivered_at", receipt.delivered_at)
    _copy_timestamp(response, "read_at", receipt.read_at)
    _copy_timestamp(response, "created_at", receipt.created_at)

    return response

def _run_db(context, operation):
    """Run one RPC database operation using its own SQLAlchemy session."""

    db = SessionLocal()

    try:
        return operation(db)

    except SQLAlchemyError:
        db.rollback()
        context.abort(
            grpc.StatusCode.INTERNAL,
            "Messaging database operation failed.",
        )

    finally:
        db.close()


# --------------------------------------------------
# Messaging gRPC servicer
# --------------------------------------------------
def _require_conversation_member(
    db,
    conversation_id: int,
    user_id: int,
    context,
):
    membership = (
        db.query(ConversationMember)
        .filter(
            ConversationMember.conversation_id == conversation_id,
            ConversationMember.user_id == user_id,
        )
        .first()
    )

    if membership is None:
        context.abort(
            grpc.StatusCode.PERMISSION_DENIED,
            "You are not a member of this conversation.",
        )

    return membership

class MessagingServicer(messaging_pb2_grpc.MessagingServiceServicer):

    # --------------------------------------------------
    # Authentication
    # --------------------------------------------------

    def _authenticated_user_id(self, context) -> int:
        authorization = None

        for item in context.invocation_metadata():
            if item.key.lower() == "authorization":
                authorization = item.value
                break

        if not isinstance(authorization, str):
            context.abort(
                grpc.StatusCode.UNAUTHENTICATED,
                "Bearer token is required.",
            )

        scheme, separator, token = authorization.partition(" ")

        if (
            scheme.lower() != "bearer"
            or not separator
            or not token.strip()
        ):
            context.abort(
                grpc.StatusCode.UNAUTHENTICATED,
                "Invalid authorization metadata.",
            )

        try:
            user = decode_access_token(token.strip())
        except ValueError:
            context.abort(
                grpc.StatusCode.UNAUTHENTICATED,
                "Invalid or expired token.",
            )

        try:
            is_valid = check_token_revocation(
                jti=user["jti"],
                user_id=user["user_id"],
                token_version=user["token_version"],
            )
        except grpc.RpcError:
            context.abort(
                grpc.StatusCode.UNAVAILABLE,
                "User authentication service is unavailable.",
            )

        if not is_valid:
            context.abort(
                grpc.StatusCode.UNAUTHENTICATED,
                "Token has been revoked.",
            )

        return user["user_id"]

    # --------------------------------------------------
    # 1. Create private conversation
    # --------------------------------------------------

    def CreatePrivateConversation(self, request, context):
        user_id = self._authenticated_user_id(context)

        try:
            participant_id = _positive_id(
                request.participant_id,
                "participant ID",
            )
        except ValueError as exc:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(exc))

        if user_id == participant_id:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "You cannot create a conversation with yourself.",
            )

        def operation(db):
            creator_member = aliased(ConversationMember)
            participant_member = aliased(ConversationMember)

            conversation = (
                db.query(ConversationModel)
                .join(
                    creator_member,
                    ConversationModel.id == creator_member.conversation_id,
                )
                .join(
                    participant_member,
                    ConversationModel.id == participant_member.conversation_id,
                )
                .filter(
                    ConversationModel.conversation_type == "private",
                    creator_member.user_id == user_id,
                    participant_member.user_id == participant_id,
                )
                .order_by(ConversationModel.created_at.asc())
                .first()
            )

            if conversation:
                return _conversation_response(conversation)

            conversation = ConversationModel(
                conversation_type="private",
            )

            db.add(conversation)
            db.flush()

            db.add_all([
                ConversationMember(
                    conversation_id=conversation.id,
                    user_id=user_id,
                ),
                ConversationMember(
                    conversation_id=conversation.id,
                    user_id=participant_id,
                ),
            ])

            db.commit()
            db.refresh(conversation)

            return _conversation_response(conversation)

        return _run_db(context, operation)

    # --------------------------------------------------
    # 2. Create group conversation
    # --------------------------------------------------

    def CreateGroupConversation(self, request, context):
        user_id = self._authenticated_user_id(context)

        try:
            group_id = _positive_id(request.group_id, "group ID")

            member_ids = {
                _positive_id(member_id, "member ID")
                for member_id in request.member_ids
            }

        except ValueError as exc:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(exc))

        member_ids.add(user_id)

        if len(member_ids) < 2:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "A group conversation requires at least two members.",
            )

        # Verify every participant against Group Service.
        for member_id in member_ids:
            try:
                membership = check_group_membership(
                    group_id,
                    member_id,
                )
            except grpc.RpcError:
                context.abort(
                    grpc.StatusCode.UNAVAILABLE,
                    "Group Service is unavailable.",
                )

            if not membership.is_member:
                context.abort(
                    grpc.StatusCode.PERMISSION_DENIED,
                    "One or more users are not members of this group.",
                )

        def operation(db):
            conversation = (
                db.query(ConversationModel)
                .filter(
                    ConversationModel.conversation_type == "group",
                    ConversationModel.group_id == group_id,
                )
                .first()
            )

            if conversation:
                existing_member = (
                    db.query(ConversationMember)
                    .filter(
                        ConversationMember.conversation_id == conversation.id,
                        ConversationMember.user_id == user_id,
                    )
                    .first()
                )

                if not existing_member:
                    context.abort(
                        grpc.StatusCode.PERMISSION_DENIED,
                        "You are not a member of this conversation.",
                    )

                return _conversation_response(conversation)

            conversation = ConversationModel(
                conversation_type="group",
                group_id=group_id,
            )

            db.add(conversation)
            db.flush()

            db.add_all([
                ConversationMember(
                    conversation_id=conversation.id,
                    user_id=member_id,
                )
                for member_id in member_ids
            ])

            db.commit()
            db.refresh(conversation)

            return _conversation_response(conversation)

        return _run_db(context, operation)

    # --------------------------------------------------
    # 3. Get user conversations
    # --------------------------------------------------

    def GetUserConversations(self, request, context):
        user_id = self._authenticated_user_id(context)

        def operation(db):
            conversations = (
                db.query(ConversationModel)
                .join(
                    ConversationMember,
                    ConversationModel.id == ConversationMember.conversation_id,
                )
                .filter(ConversationMember.user_id == user_id)
                .order_by(ConversationModel.created_at.desc())
                .all()
            )

            response = messaging_pb2.ConversationList()

            for conversation in conversations:
                response.conversations.add().CopyFrom(
                    _conversation_response(conversation)
                )

            return response

        return _run_db(context, operation)

    # --------------------------------------------------
    # 4. Get user inbox
    # --------------------------------------------------

    def GetUserInbox(self, request, context):
        user_id = self._authenticated_user_id(context)

        def operation(db):
            memberships = (
                db.query(ConversationModel, ConversationMember)
                .join(
                    ConversationMember,
                    ConversationModel.id == ConversationMember.conversation_id,
                )
                .filter(ConversationMember.user_id == user_id)
                .all()
            )

            entries = []

            for conversation, membership in memberships:

                latest_message = (
                    db.query(MessageModel)
                    .filter(
                        MessageModel.conversation_id == conversation.id,
                    )
                    .order_by(
                        MessageModel.created_at.desc(),
                        MessageModel.id.desc(),
                    )
                    .first()
                )

                participant_id = None

                if conversation.conversation_type == "private":
                    participant_id = (
                        db.query(ConversationMember.user_id)
                        .filter(
                            ConversationMember.conversation_id == conversation.id,
                            ConversationMember.user_id != user_id,
                        )
                        .scalar()
                    )

                unread_count = (
                    db.query(func.count(MessageModel.id))
                    .outerjoin(
                        MessageReceiptModel,
                        and_(
                            MessageReceiptModel.message_id == MessageModel.id,
                            MessageReceiptModel.user_id == user_id,
                        ),
                    )
                    .filter(
                        MessageModel.conversation_id == conversation.id,
                        MessageModel.sender_id != user_id,
                        MessageModel.deleted_at.is_(None),
                        MessageModel.created_at >= membership.joined_at,
                        or_(
                            MessageReceiptModel.id.is_(None),
                            MessageReceiptModel.read_at.is_(None),
                        ),
                    )
                    .scalar()
                )

                item = messaging_pb2.ConversationInbox(
                    id=conversation.id,
                    conversation_type=conversation.conversation_type,
                    unread_count=unread_count or 0,
                )

                if conversation.group_id is not None:
                    item.group_id = conversation.group_id

                if participant_id is not None:
                    item.participant_id = str(participant_id)

                if latest_message is not None:
                    item.last_message = (
                        "This message was deleted."
                        if latest_message.deleted_at is not None
                        else latest_message.content
                    )

                    item.last_message_sender_id = str(
                        latest_message.sender_id
                    )

                    _copy_timestamp(
                        item,
                        "last_message_at",
                        latest_message.created_at,
                    )

                sort_time = (
                    latest_message.created_at
                    if latest_message is not None
                    else conversation.created_at
                )

                entries.append((sort_time, item))

            entries.sort(key=lambda entry: entry[0], reverse=True)

            response = messaging_pb2.InboxList()

            for _, item in entries:
                response.conversations.add().CopyFrom(item)

            return response

        return _run_db(context, operation)

    # --------------------------------------------------
    # 5. Send message
    # --------------------------------------------------

    def SendMessage(self, request, context):
        user_id = self._authenticated_user_id(context)

        try:
            conversation_id = _positive_id(
                request.conversation_id,
                "conversation ID",
            )
        except ValueError as exc:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(exc))

        content = request.content.strip()

        if not content:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Message content cannot be empty.",
            )

        def operation(db):
            _require_conversation_member(
                db,
                conversation_id,
                user_id,
                context,
            )

            message = MessageModel(
                conversation_id=conversation_id,
                sender_id=user_id,
                content=content,
            )

            db.add(message)
            db.commit()
            db.refresh(message)

            return _message_response(message)

        return _run_db(context, operation)

    # --------------------------------------------------
    # 6. Get conversation messages
    # --------------------------------------------------

    def GetConversationMessages(self, request, context):
        user_id = self._authenticated_user_id(context)

        try:
            conversation_id = _positive_id(
                request.conversation_id,
                "conversation ID",
            )
        except ValueError as exc:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(exc))

        def operation(db):
            _require_conversation_member(
                db,
                conversation_id,
                user_id,
                context,
            )

            messages = (
                db.query(MessageModel)
                .filter(MessageModel.conversation_id == conversation_id)
                .order_by(
                    MessageModel.created_at.asc(),
                    MessageModel.id.asc(),
                )
                .all()
            )

            response = messaging_pb2.MessageList()

            for message in messages:
                response.messages.add().CopyFrom(
                    _message_response(
                        message,
                        show_deleted_placeholder=True,
                    )
                )

            return response

        return _run_db(context, operation)

    # --------------------------------------------------
    # 7. Edit message
    # --------------------------------------------------

    def EditMessage(self, request, context):
        user_id = self._authenticated_user_id(context)

        try:
            message_id = _positive_id(request.message_id, "message ID")
        except ValueError as exc:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(exc))

        content = request.content.strip()

        if not content:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Message content cannot be empty.",
            )

        def operation(db):
            message = (
                db.query(MessageModel)
                .filter(MessageModel.id == message_id)
                .first()
            )

            if message is None:
                context.abort(
                    grpc.StatusCode.NOT_FOUND,
                    "Message not found.",
                )

            _require_conversation_member(
                db,
                message.conversation_id,
                user_id,
                context,
            )

            if message.sender_id != user_id:
                context.abort(
                    grpc.StatusCode.PERMISSION_DENIED,
                    "You can only edit your own messages.",
                )

            if message.deleted_at is not None:
                context.abort(
                    grpc.StatusCode.FAILED_PRECONDITION,
                    "Deleted messages cannot be edited.",
                )

            message.content = content
            message.edited_at = datetime.now(timezone.utc)

            db.commit()
            db.refresh(message)

            return _message_response(message)

        return _run_db(context, operation)

    # --------------------------------------------------
    # 8. Delete message
    # --------------------------------------------------

    def DeleteMessage(self, request, context):
        user_id = self._authenticated_user_id(context)

        try:
            message_id = _positive_id(request.message_id, "message ID")
        except ValueError as exc:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(exc))

        def operation(db):
            message = (
                db.query(MessageModel)
                .filter(MessageModel.id == message_id)
                .first()
            )

            if message is None:
                context.abort(
                    grpc.StatusCode.NOT_FOUND,
                    "Message not found.",
                )

            _require_conversation_member(
                db,
                message.conversation_id,
                user_id,
                context,
            )

            if message.sender_id != user_id:
                context.abort(
                    grpc.StatusCode.PERMISSION_DENIED,
                    "You can only delete your own messages.",
                )

            if message.deleted_at is not None:
                context.abort(
                    grpc.StatusCode.FAILED_PRECONDITION,
                    "Message is already deleted.",
                )

            message.deleted_at = datetime.now(timezone.utc)

            db.commit()
            db.refresh(message)

            return _message_response(message)

        return _run_db(context, operation)

    # --------------------------------------------------
    # Shared receipt operation
    # --------------------------------------------------

    def _mark_receipt(self, request, context, receipt_type: str):
        user_id = self._authenticated_user_id(context)

        try:
            message_id = _positive_id(request.message_id, "message ID")
        except ValueError as exc:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(exc))

        def operation(db):
            message = (
                db.query(MessageModel)
                .filter(MessageModel.id == message_id)
                .first()
            )

            if message is None:
                context.abort(
                    grpc.StatusCode.NOT_FOUND,
                    "Message not found.",
                )

            if message.deleted_at is not None:
                context.abort(
                    grpc.StatusCode.FAILED_PRECONDITION,
                    "Deleted messages cannot receive receipts.",
                )

            if message.sender_id == user_id:
                context.abort(
                    grpc.StatusCode.INVALID_ARGUMENT,
                    "Sender cannot acknowledge their own message.",
                )

            _require_conversation_member(
                db,
                message.conversation_id,
                user_id,
                context,
            )

            receipt = (
                db.query(MessageReceiptModel)
                .filter(
                    MessageReceiptModel.message_id == message_id,
                    MessageReceiptModel.user_id == user_id,
                )
                .first()
            )

            now = datetime.now(timezone.utc)

            if receipt is None:
                receipt = MessageReceiptModel(
                    message_id=message_id,
                    user_id=user_id,
                    delivered_at=now,
                    read_at=now if receipt_type == "read" else None,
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

            return _receipt_response(receipt)

        return _run_db(context, operation)

    # --------------------------------------------------
    # 9. Mark message delivered
    # --------------------------------------------------

    def MarkMessageDelivered(self, request, context):
        return self._mark_receipt(request, context, "delivered")

    # --------------------------------------------------
    # 10. Mark message read
    # --------------------------------------------------

    def MarkMessageRead(self, request, context):
        return self._mark_receipt(request, context, "read")

    # --------------------------------------------------
    # 11. Get conversation receipts
    # --------------------------------------------------

    def GetConversationReceipts(self, request, context):
        user_id = self._authenticated_user_id(context)

        try:
            conversation_id = _positive_id(
                request.conversation_id,
                "conversation ID",
            )
        except ValueError as exc:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(exc))

        def operation(db):
            _require_conversation_member(
                db,
                conversation_id,
                user_id,
                context,
            )

            receipts = (
                db.query(MessageReceiptModel)
                .join(
                    MessageModel,
                    MessageModel.id == MessageReceiptModel.message_id,
                )
                .filter(
                    MessageModel.conversation_id == conversation_id,
                    MessageModel.sender_id == user_id,
                    MessageModel.deleted_at.is_(None),
                )
                .order_by(MessageModel.created_at.asc())
                .all()
            )

            response = messaging_pb2.ReceiptList()

            for receipt in receipts:
                response.receipts.add().CopyFrom(
                    _receipt_response(receipt)
                )

            return response

        return _run_db(context, operation)