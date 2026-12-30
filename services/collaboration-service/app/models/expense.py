from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func

from app.database import Base


class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)

    group_id = Column(Integer, nullable=False)

    paid_by = Column(Integer, nullable=False)

    title = Column(String(100), nullable=False)

    amount = Column(Float, nullable=False)

    description = Column(String(500), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())