from pydantic import BaseModel, Field
from datetime import datetime


class SettlementCreate(BaseModel):
    group_id: int
    from_user: int
    to_user: int
    amount: float = Field(..., gt=0)


class SettlementResponse(BaseModel):
    id: int
    group_id: int
    from_user: int
    to_user: int
    amount: float
    created_at: datetime

    class Config:
        from_attributes = True