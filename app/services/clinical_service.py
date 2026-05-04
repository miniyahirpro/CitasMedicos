from uuid import UUID

from sqlalchemy.orm import Session

from app.core.crypto import encryptor
from app.models.clinical_record import ClinicalRecord
from app.models.user import User, UserRole
from app.repositories.appointment_repository import AppointmentRepository
from app.repositories.clinical_repository import ClinicalRepository
from app.repositories.user_repository import UserRepository
from app.schemas.clinical import ClinicalRecordCreateRequest, ClinicalRecordResponse
from app.services.mappers import to_clinical_response


class ClinicalService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.appointment_repo = AppointmentRepository(db)
        self.clinical_repo = ClinicalRepository(db)

    def _validate_patient(self, patient_id: UUID) -> None:
        patient = self.user_repo.get_by_id(patient_id)
        if not patient or patient.role != UserRole.patient:
            raise ValueError("Paciente no valido para historia clinica")

    def create_record(self, actor: User, payload: ClinicalRecordCreateRequest) -> ClinicalRecordResponse:
        if actor.role != UserRole.doctor:
            raise PermissionError("Solo el medico puede registrar historia clinica")
        self._validate_patient(payload.patient_id)

        if payload.appointment_id:
            appointment = self.appointment_repo.get_by_id(payload.appointment_id)
            if not appointment:
                raise ValueError("La cita asociada no existe")
            if appointment.patient_id != payload.patient_id:
                raise ValueError("La cita no corresponde al paciente indicado")

        encrypted_payload = encryptor.encrypt(
            {
                "temperature_c": payload.temperature_c,
                "weight_kg": payload.weight_kg,
                "height_cm": payload.height_cm,
                "blood_pressure": payload.blood_pressure,
                "diagnosis": payload.diagnosis,
                "lab_results": payload.lab_results,
                "prescriptions": payload.prescriptions,
                "notes": payload.notes,
            }
        )
        record = ClinicalRecord(
            patient_id=payload.patient_id,
            doctor_id=actor.id,
            appointment_id=payload.appointment_id,
            encrypted_payload=encrypted_payload,
        )
        self.clinical_repo.create(record)
        self.db.commit()
        self.db.refresh(record)
        return to_clinical_response(record, encryptor.decrypt(record.encrypted_payload))

    def get_patient_history(self, actor: User, patient_id: UUID) -> list[ClinicalRecordResponse]:
        if actor.role == UserRole.patient and actor.id != patient_id:
            raise PermissionError("No tiene acceso al historial de otro paciente")
        self._validate_patient(patient_id)
        records = self.clinical_repo.list_by_patient(patient_id)
        return [to_clinical_response(item, encryptor.decrypt(item.encrypted_payload)) for item in records]
