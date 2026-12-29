
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class MessageRead(BaseModel):
    id: int
    conversation_id: int
    sender_id: int
    content: str
    message_type: str
    created_at: datetime
    edited_at: datetime | None = None
    deleted_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class MessageCreate(BaseModel):
    conversation_id: int = Field(gt=0)
    content: str = Field(min_length=1)


class MessageUpdate(BaseModel):
    content: str = Field(min_length=1)
