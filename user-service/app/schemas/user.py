from pydantic import BaseModel, EmailStr
from datetime import date

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    dob: date
    parent_email: EmailStr | None = None


class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    email_verified: bool = False

    class Config:
        from_attributes = True


class UserRegistrationResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    email_verified: bool = False
    email_sent: bool
    message: str


class ResendVerificationRequest(BaseModel):
    email: EmailStr


class EmailVerificationRequest(BaseModel):
    token: str


class MessageResponse(BaseModel):
    message: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserUpdate(BaseModel):
    username: str | None = None
    bio: str | None = None
    avatar_url: str | None = None
    dob: date | None = None

class UserProfileResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    dob: date
    bio: str | None = None
    avatar_url: str | None = None

    class Config:
        from_attributes = True

class ChangePassword(BaseModel):
    current_password: str
    new_password: str

class ForgotPassword(BaseModel):
    email: EmailStr

class ResetPassword(BaseModel):
    token: str
    new_password: str

class UserLookupRequest(BaseModel):
    email: EmailStr

class UserLookupResponse(BaseModel):
    registered: bool
    user_id: int | None = None
    email: EmailStr | None = None
    age: int | None = None
    parent_email: EmailStr | None = None

class TokenRevocationRequest(BaseModel):
    jti: str
    sub: str
    token_version: int


class TokenRevocationResponse(BaseModel):
    valid: bool