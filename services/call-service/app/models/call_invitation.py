from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    UniqueConstraint
)
from sqlalchemy.sql import func

from app.database import Base


class CallInvitation(Base):
    __tablename__ = "call_invitations"

    id = Column(Integer, primary_key=True, index=True)

    call_id = Column(
        Integer,
        ForeignKey("call_sessions.id", ondelete="CASCADE"),
        nullable=False
    )

    inviter_user_id = Column(String, nullable=False)

    invitee_user_id = Column(String, nullable=False)

    status = Column(
        String(20),
        nullable=False,
        default="PENDING"
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    responded_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "call_id",
            "invitee_user_id",
            name="unique_call_invitation"
        ),
    )
