
from sqlalchemy import (
    Column,
    Integer,
    BigInteger,
    String,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    Index,
    text,
)
from sqlalchemy.sql import func

from database import Base


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(BigInteger, primary_key=True, index=True, autoincrement=True)
    conversation_type = Column(String(20), nullable=False)
    group_id = Column(Integer, nullable=True, unique=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "conversation_type IN ('private', 'group')",
            name="check_conversation_type",
        ),
        CheckConstraint(
            """
            (conversation_type = 'private' AND group_id IS NULL)
            OR
            (conversation_type = 'group' AND group_id IS NOT NULL)
            """,
            name="check_conversation_group_id",
        ),
    )


class ConversationMember(Base):
    __tablename__ = "conversation_members"

    id = Column(BigInteger, primary_key=True, autoincrement=True)

    conversation_id = Column(
        BigInteger,
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
    )

    user_id = Column(Integer, nullable=False)

    joined_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    last_read_at = Column(DateTime(timezone=True), nullable=True)
    cleared_at = Column(DateTime(timezone=True), nullable=True)
    hidden_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "conversation_id",
            "user_id",
            name="unique_conversation_member",
        ),
        Index("idx_conversation_member_user", "user_id"),
    )


class Message(Base):
    __tablename__ = "messages"

    id = Column(BigInteger, primary_key=True, autoincrement=True)

    conversation_id = Column(
        BigInteger,
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
    )

    sender_id = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)

    message_type = Column(
        String(20),
        nullable=False,
        server_default=text("'text'"),
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    edited_at = Column(DateTime(timezone=True), nullable=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "message_type = 'text'",
            name="check_message_type",
        ),
        Index(
            "idx_message_conversation_created",
            "conversation_id",
            "created_at",
        ),
    )


class MessageReceipt(Base):
    __tablename__ = "message_receipts"

    id = Column(BigInteger, primary_key=True, autoincrement=True)

    message_id = Column(
        BigInteger,
        ForeignKey("messages.id", ondelete="CASCADE"),
        nullable=False,
    )

    user_id = Column(Integer, nullable=False)
    delivered_at = Column(DateTime(timezone=True), nullable=True)
    read_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint(
            "message_id",
            "user_id",
            name="unique_message_receipt",
        ),
        Index("idx_message_receipt_user", "user_id"),
    )


class MessageDeletion(Base):
    __tablename__ = "message_deletions"

    id = Column(BigInteger, primary_key=True, autoincrement=True)

    message_id = Column(
        BigInteger,
        ForeignKey("messages.id", ondelete="CASCADE"),
        nullable=False,
    )

    user_id = Column(Integer, nullable=False)

    deleted_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint(
            "message_id",
            "user_id",
            name="unique_message_user_deletion",
        ),
        Index("idx_message_deletion_user", "user_id"),
    )


class UserPresence(Base):
    __tablename__ = "user_presence"

    user_id = Column(Integer, primary_key=True)

    is_online = Column(
        Boolean,
        nullable=False,
        server_default=text("false"),
    )

    last_seen = Column(DateTime(timezone=True), nullable=True)

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
