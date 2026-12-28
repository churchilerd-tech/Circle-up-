from enum import Enum


class CallType(str, Enum):
    ONE_TO_ONE = "ONE_TO_ONE"
    GROUP = "GROUP"


class MediaType(str, Enum):
    AUDIO = "AUDIO"
    VIDEO = "VIDEO"

class CallStatus(str, Enum):
    RINGING = "RINGING"
    ACTIVE = "ACTIVE"
    ENDED = "ENDED"
    CANCELLED = "CANCELLED"
    MISSED = "MISSED"


class ParticipantStatus(str, Enum):
    INVITED = "INVITED"
    JOINED = "JOINED"
    REJECTED = "REJECTED"
    LEFT = "LEFT"
    MISSED = "MISSED"


class InvitationStatus(str, Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"

from pydantic import BaseModel, Field
from typing import List


class CallCreate(BaseModel):
    call_type: CallType
    media_type: MediaType
    group_id: int | None = None
    participant_user_ids: List[str] = Field(default_factory=list)

class CallInvitationCreate(BaseModel):
    invitee_user_id: str

from datetime import datetime


class CallResponse(BaseModel):
    id: int
    call_type: CallType
    media_type: MediaType
    initiator_user_id: str
    group_id: int | None
    livekit_room_name: str
    status: CallStatus
    started_at: datetime | None
    ended_at: datetime | None
    created_at: datetime

    class Config:
        from_attributes = True

class ParticipantResponse(BaseModel):
    id: int
    call_id: int
    user_id: str
    participant_status: ParticipantStatus
    joined_at: datetime | None
    left_at: datetime | None
    created_at: datetime

    class Config:
        from_attributes = True

class InvitationResponse(BaseModel):
    id: int
    call_id: int
    inviter_user_id: str
    invitee_user_id: str
    status: InvitationStatus
    created_at: datetime
    responded_at: datetime | None

    class Config:
        from_attributes = True
