from pydantic import BaseModel, Field
from datetime import datetime


class SharedMediaCreate(BaseModel):
    group_id: int
    uploaded_by: int
    media_type: str = Field(..., pattern="^(image|video)$")
    media_url: str
    public_id: str


class SharedMediaResponse(BaseModel):
    id: int
    group_id: int
    uploaded_by: int
    media_type: str
    media_url: str
    public_id: str
    created_at: datetime

    model_config = {"from_attributes": True}