from datetime import date, datetime, time
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.appointment import AppointmentStatus


class AppointmentCreateRequest(BaseModel):
    appointment_date: date
    appointment_time: time
    reason: str | None = Field(default=None, max_length=800)
    patient_id: UUID | None = None


class AppointmentUpdateRequest(BaseModel):
    appointment_date: date | None = None
    appointment_time: time | None = None
    reason: str | None = Field(default=None, max_length=800)
    status: AppointmentStatus | None = None


class AppointmentResponse(BaseModel):
    id: UUID
    patient_id: UUID
    patient_name: str
    doctor_id: UUID
    appointment_date: date
    appointment_time: time
    reason: str | None
    status: AppointmentStatus
    created_at: datetime
    updated_at: datetime
