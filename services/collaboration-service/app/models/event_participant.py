from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.sql import func

from app.database import Base


class EventParticipant(Base):
    __tablename__ = "event_participants"

    id = Column(Integer, primary_key=True, index=True)

    event_id = Column(Integer,ForeignKey("events.id"),nullable=False)

    user_id = Column(Integer, nullable=False)

    status = Column(String(20), default="going")

    created_at = Column(DateTime(timezone=True),server_default=func.now())

    __table_args__ = (UniqueConstraint("event_id", "user_id"),)