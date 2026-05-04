from datetime import date
from uuid import UUID

from pydantic import BaseModel

from app.schemas.appointment import AppointmentResponse
from app.schemas.clinical import ClinicalRecordResponse
from app.schemas.patient import PatientResponse


class AppointmentCalendarResponse(BaseModel):
    report_date: date | None
    total: int
    appointments: list[AppointmentResponse]


class ClinicalHistoryReportResponse(BaseModel):
    patient: PatientResponse
    entries: list[ClinicalRecordResponse]


class PatientListResponse(BaseModel):
    total: int
    patients: list[PatientResponse]


class ReportAccessResponse(BaseModel):
    user_id: UUID
    role: str
