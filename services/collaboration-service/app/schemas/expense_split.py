from pydantic import BaseModel, Field
from typing import List


class ExpenseSplitCreate(BaseModel):
    user_id: int
    amount: float = Field(..., gt=0)


class ExpenseSplitResponse(BaseModel):
    id: int
    expense_id: int
    user_id: int
    amount: float
    is_paid: bool

    class Config:
        from_attributes = True


class ExpenseSplitRequest(BaseModel):
    splits: List[ExpenseSplitCreate]