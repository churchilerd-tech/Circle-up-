
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, UniqueConstraint, text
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
