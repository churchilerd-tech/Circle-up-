from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from app.database import Base


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)

    group_id = Column(Integer, nullable=False)

    created_by = Column(Integer, nullable=False)

    title = Column(String(150), nullable=False)

    description = Column(String(500), nullable=True)

    location = Column(String(200), nullable=True)

    event_date = Column(DateTime(timezone=True), nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())