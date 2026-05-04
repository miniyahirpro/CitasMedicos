from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ClinicalRecordCreateRequest(BaseModel):
    patient_id: UUID
    appointment_id: UUID | None = None
    temperature_c: float = Field(ge=30, le=45)
    weight_kg: float = Field(ge=1, le=300)
    height_cm: float = Field(ge=20, le=250)
    blood_pressure: str = Field(min_length=3, max_length=20)
    diagnosis: str = Field(min_length=3, max_length=4000)
    lab_results: str | None = Field(default=None, max_length=4000)
    prescriptions: str | None = Field(default=None, max_length=4000)
    notes: str | None = Field(default=None, max_length=4000)


class ClinicalRecordResponse(BaseModel):
    id: UUID
    patient_id: UUID
    doctor_id: UUID
    appointment_id: UUID | None
    temperature_c: float
    weight_kg: float
    height_cm: float
    blood_pressure: str
    diagnosis: str
    lab_results: str | None
    prescriptions: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
