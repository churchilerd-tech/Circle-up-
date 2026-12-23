from pydantic import BaseModel
from typing import Optional,Literal
from datetime import datetime


class EventParticipantCreate(BaseModel):
    user_id: int


class EventParticipantResponse(BaseModel):
    id: int
    event_id: int
    user_id: int
    status: str
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class EventParticipantUpdate(BaseModel):
    status: Literal["going", "maybe", "not_going"]