from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.patient import SexEnum


class PatientRegisterRequest(BaseModel):
    username: str = Field(min_length=4, max_length=50)
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=3, max_length=120)
    address: str = Field(min_length=3, max_length=255)
    email: str
    phone: str = Field(min_length=7, max_length=30)
    age: int = Field(ge=0, le=130)
    sex: SexEnum


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime


class CurrentUserResponse(BaseModel):
    id: UUID
    username: str
    role: str
