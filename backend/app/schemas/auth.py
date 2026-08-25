from pydantic import BaseModel, EmailStr, Field


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str


class SignupResponse(BaseModel):
    user_id: str
    email: EmailStr


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    user_id: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class SessionResponse(BaseModel):
    authenticated: bool
    user_id: str | None = None
    onboarding_complete: bool | None = None
