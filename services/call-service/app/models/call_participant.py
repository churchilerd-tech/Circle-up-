from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.sql import func

from app.database import Base


class CallParticipant(Base):
    __tablename__ = "call_participants"

    id = Column(Integer, primary_key=True, index=True)

    call_id = Column(
        Integer,
        ForeignKey("call_sessions.id", ondelete="CASCADE"),
        nullable=False
    )

    user_id = Column(String, nullable=False)

    participant_status = Column(
        String(20),
        nullable=False,
        default="INVITED"
    )

    joined_at = Column(DateTime(timezone=True), nullable=True)

    left_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "call_id",
            "user_id",
            name="unique_call_participant"
        ),
    )
