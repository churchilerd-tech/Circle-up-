from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime

from app.database import Base


class WebhookEvent(Base):
    __tablename__ = "processed_livekit_webhook_events"

    id = Column(String(100), primary_key=True)

    event_type = Column(String(100), nullable=False)

    room_name = Column(String(255), nullable=True)

    processed_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )
