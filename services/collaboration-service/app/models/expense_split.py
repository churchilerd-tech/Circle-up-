from sqlalchemy import Column, Integer, Float, Boolean, ForeignKey
from app.database import Base

class ExpenseSplit(Base):
    __tablename__ = "expense_splits"

    id = Column(Integer, primary_key=True, index=True)

    expense_id = Column(Integer, ForeignKey("expenses.id"), nullable=False)

    user_id = Column(Integer, nullable=False)

    amount = Column(Float, nullable=False)

    is_paid = Column(Boolean, default=False)