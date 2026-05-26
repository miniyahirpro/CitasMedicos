from datetime import date, time
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.locks import LockAcquisitionError, slot_lock
from app.models.appointment import Appointment, AppointmentStatus
from app.models.user import User, UserRole
from app.repositories.appointment_repository import AppointmentRepository
from app.repositories.notification_repository import NotificationRepository
from app.repositories.patient_repository import PatientRepository
from app.repositories.user_repository import UserRepository
from app.schemas.appointment import (
    AppointmentCreateRequest,
    AppointmentResponse,
    AppointmentUpdateRequest,
)
from app.services.mappers import to_appointment_response


class AppointmentService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.appointment_repo = AppointmentRepository(db)
        self.notification_repo = NotificationRepository(db)
        self.patient_repo = PatientRepository(db)
        self.user_repo = UserRepository(db)

    def _get_doctor_id(self) -> UUID:
        doctor = self.user_repo.get_first_doctor()
        if not doctor:
            raise ValueError("No existe un medico administrador registrado")
        return doctor.id

    def _patient_name(self, patient_id: UUID) -> str:
        profile = self.patient_repo.get_by_user_id(patient_id)
        return profile.full_name if profile else "Paciente"

    def _validate_slot_or_raise(
        self,
        appointment_date: date,
        appointment_time: time,
        ignore_appointment_id: UUID | None = None,
    ) -> None:
        existing = self.appointment_repo.get_by_slot(appointment_date, appointment_time)
        if existing and existing.id != ignore_appointment_id:
            raise ValueError("El horario seleccionado ya se encuentra reservado")

    def create_appointment(self, actor: User, payload: AppointmentCreateRequest) -> AppointmentResponse:
        doctor_id = self._get_doctor_id()
        if actor.role == UserRole.patient:
            patient_id = actor.id
        else:
            if payload.patient_id is None:
                raise ValueError("El medico debe indicar el paciente para registrar la cita")
            patient = self.user_repo.get_by_id(payload.patient_id)
            if not patient or patient.role != UserRole.patient:
                raise ValueError("Paciente invalido para la cita")
            patient_id = patient.id

        slot_key = f"{payload.appointment_date.isoformat()}-{payload.appointment_time.strftime('%H:%M')}"
        try:
            with slot_lock.lock_slot(slot_key):
                self._validate_slot_or_raise(payload.appointment_date, payload.appointment_time)
                appointment = Appointment(
                    patient_id=patient_id,
                    doctor_id=doctor_id,
                    created_by_id=actor.id,
                    appointment_date=payload.appointment_date,
                    appointment_time=payload.appointment_time,
                    reason=payload.reason,
                    status=AppointmentStatus.scheduled,
                )
                self.appointment_repo.create(appointment)
                self.db.commit()
                self.db.refresh(appointment)
        except LockAcquisitionError as exc:
            raise ValueError(str(exc)) from exc
        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError("No fue posible reservar la cita por conflicto de horario") from exc

        if actor.role == UserRole.doctor:
            self.notification_repo.create(
                user_id=patient_id,
                title="Nueva cita registrada por el medico",
                message=(
                    "Se registro una cita para el "
                    f"{payload.appointment_date.isoformat()} a las {payload.appointment_time.strftime('%H:%M')}."
                ),
            )
            self.db.commit()
        elif actor.role == UserRole.patient:
            self.notification_repo.create(
                user_id=doctor_id,
                title="Nueva cita registrada por paciente",
                message=(
                    f"El paciente {actor.username} registro una cita para el "
                    f"{payload.appointment_date.isoformat()} a las {payload.appointment_time.strftime('%H:%M')}."
                ),
            )
            self.db.commit()

        return to_appointment_response(appointment, self._patient_name(appointment.patient_id))

    def list_mine(self, actor: User) -> list[AppointmentResponse]:
        appointments = self.appointment_repo.list_for_patient(actor.id)
        return [to_appointment_response(item, self._patient_name(item.patient_id)) for item in appointments]

    def list_all(self, report_date: date | None = None) -> list[AppointmentResponse]:
        appointments = self.appointment_repo.list_all(report_date=report_date)
        return [to_appointment_response(item, self._patient_name(item.patient_id)) for item in appointments]

    def update_appointment(
        self,
        actor: User,
        appointment_id: UUID,
        payload: AppointmentUpdateRequest,
    ) -> AppointmentResponse:
        appointment = self.appointment_repo.get_by_id(appointment_id)
        if not appointment:
            raise ValueError("Cita no encontrada")
        if actor.role == UserRole.patient and appointment.patient_id != actor.id:
            raise PermissionError("No tiene permiso para modificar esta cita")

        new_date = payload.appointment_date or appointment.appointment_date
        new_time = payload.appointment_time or appointment.appointment_time
        slot_changed = new_date != appointment.appointment_date or new_time != appointment.appointment_time
        if slot_changed:
            slot_key = f"{new_date.isoformat()}-{new_time.strftime('%H:%M')}"
            try:
                with slot_lock.lock_slot(slot_key):
                    self._validate_slot_or_raise(new_date, new_time, ignore_appointment_id=appointment.id)
                    appointment.appointment_date = new_date
                    appointment.appointment_time = new_time
            except LockAcquisitionError as exc:
                raise ValueError(str(exc)) from exc
        if payload.reason is not None:
            appointment.reason = payload.reason
        if payload.status is not None:
            appointment.status = payload.status

        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError("El horario actualizado entra en conflicto con otra cita") from exc

        if actor.role == UserRole.doctor:
            self.notification_repo.create(
                user_id=appointment.patient_id,
                title="Cita actualizada por el medico",
                message=(
                    "Tu cita quedo actualizada para el "
                    f"{appointment.appointment_date.isoformat()} a las {appointment.appointment_time.strftime('%H:%M')}."
                ),
            )
            self.db.commit()
        elif actor.role == UserRole.patient:
            self.notification_repo.create(
                user_id=appointment.doctor_id,
                title="Cita actualizada por paciente",
                message=(
                    f"El paciente {actor.username} actualizo su cita para el "
                    f"{appointment.appointment_date.isoformat()} a las {appointment.appointment_time.strftime('%H:%M')}."
                ),
            )
            self.db.commit()

        self.db.refresh(appointment)
        return to_appointment_response(appointment, self._patient_name(appointment.patient_id))

    def delete_appointment(self, actor: User, appointment_id: UUID) -> None:
        appointment = self.appointment_repo.get_by_id(appointment_id)
        if not appointment:
            raise ValueError("Cita no encontrada")
        if actor.role == UserRole.patient and appointment.patient_id != actor.id:
            raise PermissionError("No tiene permiso para eliminar esta cita")

        if actor.role == UserRole.doctor:
            self.notification_repo.create(
                user_id=appointment.patient_id,
                title="Cita eliminada por el medico",
                message=(
                    "Se elimino tu cita del "
                    f"{appointment.appointment_date.isoformat()} a las {appointment.appointment_time.strftime('%H:%M')}."
                ),
            )
        self.appointment_repo.delete(appointment)
        self.db.commit()
