from datetime import date
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.models.appointment import Appointment, AppointmentStatus


class AppointmentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, appointment: Appointment) -> Appointment:
        self.db.add(appointment)
        self.db.flush()
        return appointment

    def get_by_id(self, appointment_id: UUID) -> Appointment | None:
        return self.db.get(Appointment, appointment_id)

    def get_by_slot(self, appointment_date: date, appointment_time) -> Appointment | None:
        stmt = select(Appointment).where(
            and_(
                Appointment.appointment_date == appointment_date,
                Appointment.appointment_time == appointment_time,
                Appointment.status == AppointmentStatus.scheduled,
            )
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_for_patient(self, patient_id: UUID) -> list[Appointment]:
        stmt = (
            select(Appointment)
            .where(Appointment.patient_id == patient_id)
            .order_by(Appointment.appointment_date, Appointment.appointment_time)
        )
        return list(self.db.execute(stmt).scalars())

    def list_all(self, report_date: date | None = None) -> list[Appointment]:
        stmt = select(Appointment).order_by(Appointment.appointment_date, Appointment.appointment_time)
        if report_date:
            stmt = stmt.where(Appointment.appointment_date == report_date)
        return list(self.db.execute(stmt).scalars())

    def delete(self, appointment: Appointment) -> None:
        self.db.delete(appointment)
