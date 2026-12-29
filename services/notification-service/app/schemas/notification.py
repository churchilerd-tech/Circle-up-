from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class NotificationCreate(BaseModel):
    recipient_user_id: str = Field(min_length=1)
    recipient_email: str = Field(min_length=3)

    notification_type: str = Field(min_length=1)
    subject: str = Field(min_length=1)
    message: str = Field(min_length=1)

    source_service: str = Field(min_length=1)
    idempotency_key: str = Field(min_length=1)

    payload: dict[str, Any] | None = None


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    recipient_user_id: str
    recipient_email: str

    notification_type: str
    subject: str
    message: str

    source_service: str
    idempotency_key: str

    payload: dict[str, Any] | None = None

    status: str
    error_message: str | None = None

    is_read: bool
    created_at: datetime
    sent_at: datetime | None = None
    read_at: datetime | None = None


class NotificationListResponse(BaseModel):
    notifications: list[NotificationResponse]
    total: int
    unread_count: int


class UnreadCountResponse(BaseModel):
    unread_count: int


class NotificationReadResponse(BaseModel):
    message: str
    notification: NotificationResponse


class MarkAllReadResponse(BaseModel):
    message: str
    updated_count: int
