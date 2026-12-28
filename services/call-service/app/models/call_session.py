from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func

from app.database import Base


class CallSession(Base):
    __tablename__ = "call_sessions"

    id = Column(Integer, primary_key=True, index=True)

    call_type = Column(String(20), nullable=False)
    media_type = Column(String(20), nullable=False)

    initiator_user_id = Column(String, nullable=False)

    group_id = Column(Integer, nullable=True)

    livekit_room_name = Column(String, unique=True, nullable=False)

    status = Column(String(20), nullable=False, default="RINGING")

    started_at = Column(DateTime(timezone=True), nullable=True)

    ended_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
