from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# Data received when creating an expense
class ExpenseCreate(BaseModel):
    group_id: int
    paid_by: int
    title: str = Field(..., min_length=1, max_length=100)
    amount: float = Field(..., gt=0)
    description: Optional[str] = None

class ExpenseUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=100)
    amount: Optional[float] = Field(None, gt=0)
    description: Optional[str] = None

# Data returned when displaying an expense
class ExpenseResponse(BaseModel):
    id: int
    group_id: int
    paid_by: int
    title: str
    amount: float
    description: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True