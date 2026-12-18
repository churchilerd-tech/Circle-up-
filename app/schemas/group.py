from pydantic import BaseModel

class GroupCreate(BaseModel):
    group_name: str
    created_by: int
    description: str | None = None
    profile_image_url: str | None = None

class GroupResponse(BaseModel):
    message: str
    group_id: int
class AddMember(BaseModel):
    group_id: int
    user_id: int