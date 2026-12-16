from pydantic import BaseModel

class GroupCreate(BaseModel):
    group_name: str
    created_by: int

class GroupResponse(BaseModel):
    message: str
    group_id: int