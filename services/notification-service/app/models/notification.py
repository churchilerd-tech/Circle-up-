from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Boolean,
    JSON,
    UniqueConstraint,
    text,
)

from app.database import Base


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)

    recipient_user_id = Column(
        String,
        nullable=False,
        index=True
    )

    recipient_email = Column(String, nullable=False)

    notification_type = Column(
        String,
        nullable=False,
        index=True
    )

    subject = Column(String, nullable=False)
    message = Column(Text, nullable=False)

    source_service = Column(String, nullable=False)
    idempotency_key = Column(String, nullable=False)

    payload = Column(JSON, nullable=True)

    status = Column(
        String,
        nullable=False,
        default="pending"
    )

    error_message = Column(Text, nullable=True)

    is_read = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false")
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    sent_at = Column(DateTime(timezone=True), nullable=True)

    read_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "idempotency_key",
            "recipient_user_id",
            name="uq_notification_idempotency_recipient"
        ),
    )
