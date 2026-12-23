from pydantic import BaseModel, Field
from datetime import datetime


class SharedLocationCreate(BaseModel):
    group_id: int
    user_id: int
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


class SharedLocationResponse(BaseModel):
    id: int
    group_id: int
    user_id: int
    latitude: float
    longitude: float
    updated_at: datetime

    model_config = {"from_attributes": True}