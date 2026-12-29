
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


# ==========================================
# 1. CONVERSATION MODEL
# ==========================================

class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(BigInteger, primary_key=True, index=True, autoincrement=True)

    # private or group
    conversation_type = Column(String(20), nullable=False)

    # References Group Service group_id.
    # No foreign key because Group Service has a separate database.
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


# ==========================================
# 2. CONVERSATION MEMBER MODEL
# ==========================================

class ConversationMember(Base):
    __tablename__ = "conversation_members"

    id = Column(BigInteger, primary_key=True, autoincrement=True)

    conversation_id = Column(
        BigInteger,
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
    )

    # User ID comes from User Service.
    user_id = Column(Integer, nullable=False)

    joined_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    last_read_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "conversation_id",
            "user_id",
            name="unique_conversation_member",
        ),
        Index("idx_conversation_member_user", "user_id"),
    )


# ==========================================
# 3. MESSAGE MODEL
# ==========================================

class Message(Base):
    __tablename__ = "messages"

    id = Column(BigInteger, primary_key=True, autoincrement=True)

    conversation_id = Column(
        BigInteger,
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Sender ID comes from User Service.
    sender_id = Column(Integer, nullable=False)

    content = Column(Text, nullable=False)

    # Messaging Service currently handles text messages.
    # Media will be integrated with the separate Media Service.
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

    # Soft delete: preserve the message record.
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


# ==========================================
# 4. MESSAGE RECEIPT MODEL
# ==========================================

class MessageReceipt(Base):
    __tablename__ = "message_receipts"

    id = Column(BigInteger, primary_key=True, autoincrement=True)

    message_id = Column(
        BigInteger,
        ForeignKey("messages.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Recipient ID comes from User Service.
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


# ==========================================
# 5. USER PRESENCE MODEL
# ==========================================

class UserPresence(Base):
    __tablename__ = "user_presence"

    # User ID is the primary key.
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
