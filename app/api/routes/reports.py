from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.report import (
    AppointmentCalendarResponse,
    ClinicalHistoryReportResponse,
    PatientListResponse,
)
from app.services.report_service import ReportService

router = APIRouter()


@router.get("/patients", response_model=PatientListResponse)
def report_patients(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PatientListResponse:
    if current_user.role != UserRole.doctor:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Solo el medico puede consultar")
    return ReportService(db).patient_list()


@router.get("/calendar", response_model=AppointmentCalendarResponse)
def report_calendar(
    report_date: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AppointmentCalendarResponse:
    if current_user.role != UserRole.doctor:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Solo el medico puede consultar")
    return ReportService(db).appointment_calendar(report_date)


@router.get("/clinical-history/{patient_id}", response_model=ClinicalHistoryReportResponse)
def report_clinical_history(
    patient_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ClinicalHistoryReportResponse:
    try:
        return ReportService(db).clinical_history(current_user, patient_id)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/clinical-history/by-username/{username}", response_model=ClinicalHistoryReportResponse)
def report_clinical_history_by_username(
    username: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ClinicalHistoryReportResponse:
    user = UserRepository(db).get_by_username(username)
    if not user or user.role != UserRole.patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paciente no encontrado")
    try:
        return ReportService(db).clinical_history(current_user, user.id)
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
