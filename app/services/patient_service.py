from uuid import UUID

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import User, UserRole
from app.repositories.patient_repository import PatientRepository
from app.repositories.user_repository import UserRepository
from app.schemas.patient import PatientResponse, PatientUpdateRequest
from app.services.mappers import to_patient_response


class PatientService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.patient_repo = PatientRepository(db)

    def _get_patient_entities(self, patient_user_id: UUID) -> tuple[User, PatientResponse]:
        user = self.user_repo.get_by_id(patient_user_id)
        if not user or user.role != UserRole.patient:
            raise ValueError("Paciente no encontrado")
        profile = self.patient_repo.get_by_user_id(user.id)
        if not profile:
            raise ValueError("Perfil de paciente no encontrado")
        return user, to_patient_response(profile, user)

    def list_patients(self) -> list[PatientResponse]:
        profiles = self.patient_repo.list_all()
        response: list[PatientResponse] = []
        for profile in profiles:
            user = self.user_repo.get_by_id(profile.user_id)
            if not user:
                continue
            response.append(to_patient_response(profile, user))
        return response

    def get_patient(self, patient_user_id: UUID) -> PatientResponse:
        _, patient = self._get_patient_entities(patient_user_id)
        return patient

    def get_patient_by_username(self, username: str) -> PatientResponse:
        user = self.user_repo.get_by_username(username)
        if not user or user.role != UserRole.patient:
            raise ValueError("Paciente no encontrado")
        _, patient = self._get_patient_entities(user.id)
        return patient

    def update_patient(self, patient_user_id: UUID, payload: PatientUpdateRequest) -> PatientResponse:
        user = self.user_repo.get_by_id(patient_user_id)
        if not user or user.role != UserRole.patient:
            raise ValueError("Paciente no encontrado")
        profile = self.patient_repo.get_by_user_id(patient_user_id)
        if not profile:
            raise ValueError("Perfil de paciente no encontrado")

        if payload.email and payload.email != profile.email:
            existing = self.patient_repo.get_by_email(payload.email)
            if existing:
                raise ValueError("El correo ingresado ya se encuentra en uso")
            profile.email = payload.email
        if payload.full_name is not None:
            profile.full_name = payload.full_name
        if payload.address is not None:
            profile.address = payload.address
        if payload.phone is not None:
            profile.phone = payload.phone
        if payload.age is not None:
            profile.age = payload.age
        if payload.sex is not None:
            profile.sex = payload.sex
        if payload.password:
            user.password_hash = hash_password(payload.password)

        self.db.commit()
        self.db.refresh(profile)
        self.db.refresh(user)
        return to_patient_response(profile, user)

    def delete_patient(self, patient_user_id: UUID) -> None:
        user = self.user_repo.get_by_id(patient_user_id)
        if not user or user.role != UserRole.patient:
            raise ValueError("Paciente no encontrado")
        self.db.delete(user)
        self.db.commit()
