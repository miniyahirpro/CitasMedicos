from datetime import date
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.user import User, UserRole
from app.repositories.patient_repository import PatientRepository
from app.repositories.user_repository import UserRepository
from app.schemas.report import (
    AppointmentCalendarResponse,
    ClinicalHistoryReportResponse,
    PatientListResponse,
)
from app.services.appointment_service import AppointmentService
from app.services.clinical_service import ClinicalService
from app.services.mappers import to_patient_response


class ReportService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.patient_repo = PatientRepository(db)
        self.appointment_service = AppointmentService(db)
        self.clinical_service = ClinicalService(db)

    def patient_list(self) -> PatientListResponse:
        profiles = self.patient_repo.list_all()
        patients = []
        for profile in profiles:
            user = self.user_repo.get_by_id(profile.user_id)
            if user and user.role == UserRole.patient:
                patients.append(to_patient_response(profile, user))
        return PatientListResponse(total=len(patients), patients=patients)

    def appointment_calendar(self, report_date: date | None = None) -> AppointmentCalendarResponse:
        appointments = self.appointment_service.list_all(report_date=report_date)
        return AppointmentCalendarResponse(
            report_date=report_date, total=len(appointments), appointments=appointments
        )

    def clinical_history(self, actor: User, patient_id: UUID) -> ClinicalHistoryReportResponse:
        if actor.role == UserRole.patient and actor.id != patient_id:
            raise PermissionError("No tiene permiso para consultar otro historial")
        profile = self.patient_repo.get_by_user_id(patient_id)
        user = self.user_repo.get_by_id(patient_id)
        if not profile or not user or user.role != UserRole.patient:
            raise ValueError("Paciente no encontrado")
        entries = self.clinical_service.get_patient_history(actor, patient_id)
        return ClinicalHistoryReportResponse(patient=to_patient_response(profile, user), entries=entries)
