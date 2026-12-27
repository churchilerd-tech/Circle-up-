from datetime import datetime

from pydantic import BaseModel, ConfigDict


class MessageReceiptRead(BaseModel):
    id: int
    message_id: int
    user_id: int
    delivered_at: datetime | None = None
    read_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
