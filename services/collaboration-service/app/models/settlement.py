from sqlalchemy import Column, Integer, Float, DateTime
from sqlalchemy.sql import func
from app.database import Base


class Settlement(Base):
    __tablename__ = "settlements"

    id = Column(Integer, primary_key=True, index=True)

    group_id = Column(Integer, nullable=False)

    from_user = Column(Integer, nullable=False)

    to_user = Column(Integer, nullable=False)

    amount = Column(Float, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())