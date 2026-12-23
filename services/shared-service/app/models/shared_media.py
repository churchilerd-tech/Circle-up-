from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func

from app.database import Base


class SharedMedia(Base):
    __tablename__ = "shared_media"

    id = Column(Integer, primary_key=True, index=True)

    group_id = Column(Integer, nullable=False)

    uploaded_by = Column(Integer, nullable=False)

    media_type = Column(String(20), nullable=False)

    media_url = Column(String(500), nullable=False)

    public_id = Column(String(255), nullable=False, unique=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )