from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class EventCreate(BaseModel):
    group_id: int
    created_by: int
    title: str
    description: Optional[str] = None
    location: Optional[str] = None
    event_date: datetime


class EventUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    event_date: Optional[datetime] = None


class EventResponse(BaseModel):
    id: int
    group_id: int
    created_by: int
    title: str
    description: Optional[str]
    location: Optional[str]
    event_date: datetime
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}