
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    Boolean,
    text
)

from database import Base


class Group(Base):
    __tablename__ = "groups"

    group_id = Column(Integer, primary_key=True, autoincrement=True)
    group_name = Column(String(100), nullable=False)
    created_by = Column(Integer, nullable=False)
    created_at = Column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
    description = Column(Text, nullable=True)
    profile_image_url = Column(Text, nullable=True)


class GroupMember(Base):
    __tablename__ = "group_members"

    __table_args__ = (
        UniqueConstraint("group_id", "user_id"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)

    group_id = Column(
        Integer,
        ForeignKey("groups.group_id", ondelete="CASCADE"),
        nullable=False
    )

    user_id = Column(Integer, nullable=False)
    role = Column(String(20), server_default=text("'member'"))
    joined_at = Column(DateTime, server_default=text("CURRENT_TIMESTAMP"))


class GroupInvitation(Base):
    __tablename__ = "group_invitations"

    invitation_id = Column(Integer, primary_key=True, autoincrement=True)

    group_id = Column(
        Integer,
        ForeignKey("groups.group_id", ondelete="CASCADE"),
        nullable=False
    )

    invited_by_user_id = Column(Integer, nullable=False)
    invitee_user_id = Column(Integer, nullable=False)
    invitee_email = Column(String(255), nullable=False)

    parent_email = Column(String(255), nullable=True)
    parent_user_id = Column(Integer, nullable=True)

    invitation_status = Column(
        String(20),
        nullable=False,
        server_default=text("'pending'")
    )

    parent_approval_status = Column(
        String(20),
        nullable=False,
        server_default=text("'not_required'")
    )

    parent_approval_token_hash = Column(
        String(255),
        nullable=True,
        unique=True
    )

    parent_approval_expires_at = Column(DateTime, nullable=True)
    parent_approved_at = Column(DateTime, nullable=True)
    invitation_expires_at = Column(DateTime, nullable=True)
    responded_at = Column(DateTime, nullable=True)

    created_at = Column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP")
    )


class GroupSettings(Base):
    __tablename__ = "group_settings"

    __table_args__ = (
        UniqueConstraint("group_id"),
        CheckConstraint("max_members >= 1 AND max_members <= 50"),
    )

    settings_id = Column(Integer, primary_key=True, autoincrement=True)

    group_id = Column(
        Integer,
        ForeignKey("groups.group_id", ondelete="CASCADE"),
        nullable=False
    )

    max_members = Column(Integer, nullable=False)
    allow_member_invites = Column(Boolean, nullable=False)
    allow_member_leave = Column(Boolean, nullable=False)
    allow_member_edit_details = Column(Boolean, nullable=False)
