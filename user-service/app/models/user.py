from sqlalchemy import Boolean, Column, Integer, String, Date, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from datetime import datetime, timezone

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    username = Column("name", String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    parent_email = Column(String, nullable=True)
    password = Column("password_hash", String, nullable=False)

    reset_token_hash = Column(String, nullable=True)

    reset_token_expires_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    email_verified = Column(
        Boolean,
        nullable=False,
        default=False
    )
    verification_token_hash = Column(String, nullable=True)
    verification_token_expires_at = Column(
        DateTime(timezone=True),
        nullable=True
    )
    verification_email_sent_at = Column(
        DateTime(timezone=True),
        nullable=True
    )
    
    dob = Column(Date, nullable=False)

    bio = Column(String, nullable=True)
    avatar_url = Column(String, nullable=True)

    role = Column(String, nullable=False, default="user")
    status = Column(String, nullable=False, default="active")
    token_version = Column(Integer, nullable=False, default=0)

    privacy = Column(JSONB, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )