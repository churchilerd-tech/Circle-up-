
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from datetime import datetime


class GroupCreate(BaseModel):
    group_name: str
    created_by: int
    description: str | None = None
    profile_image_url: str | None = None

    max_members: int = Field(ge=1, le=50)
    allow_member_invites: bool
    allow_member_leave: bool
    allow_member_edit_details: bool


class GroupResponse(BaseModel):
    message: str
    group_id: int


class AddMember(BaseModel):
    group_id: int
    user_id: int


class InvitationCreate(BaseModel):
    group_id: int
    invitee_email: EmailStr


class InvitationResponse(BaseModel):
    invitation_id: int
    group_id: int
    invited_by_user_id: int
    invitee_user_id: int
    invitee_email: EmailStr
    invitation_status: str
    parent_approval_status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GroupSettingsUpdate(BaseModel):
    max_members: int = Field(ge=1, le=50)
    allow_member_invites: bool
    allow_member_leave: bool
    allow_member_edit_details: bool
