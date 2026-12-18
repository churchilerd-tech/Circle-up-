from pydantic import BaseModel, EmailStr
from datetime import date


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    dob: date


class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr

    class Config:
        from_attributes = True


class UserLogin(BaseModel):
    email: EmailStr
    password: str