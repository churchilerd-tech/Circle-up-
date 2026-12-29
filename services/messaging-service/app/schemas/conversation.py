from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

class PrivateConversationCreate(BaseModel):
    participant_id: int = Field(gt=0)


class GroupConversationCreate(BaseModel):
    group_id: int = Field(gt=0)
    member_ids: list[int] = Field(min_length=1)

class ConversationRead(BaseModel):
    id: int
    conversation_type: str
    group_id: int | None = None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)
# Response schema for the messaging inbox
class ConversationInboxRead(BaseModel):
    id: int
    conversation_type: str
    group_id: int | None = None
    participant_id: int | None = None
    last_message: str | None = None
    last_message_sender_id: int | None = None
    last_message_at: datetime | None = None
    unread_count: int = 0

    model_config = ConfigDict(from_attributes=True)