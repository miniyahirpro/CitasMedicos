from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.patient import SexEnum


class PatientUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=3, max_length=120)
    address: str | None = Field(default=None, min_length=3, max_length=255)
    email: str | None = None
    phone: str | None = Field(default=None, min_length=7, max_length=30)
    age: int | None = Field(default=None, ge=0, le=130)
    sex: SexEnum | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)


class PatientResponse(BaseModel):
    user_id: UUID
    username: str
    full_name: str
    address: str
    email: str
    phone: str
    age: int
    sex: SexEnum
    created_at: datetime
    updated_at: datetime
