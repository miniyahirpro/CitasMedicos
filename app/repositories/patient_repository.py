from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.patient import PatientProfile, SexEnum


class PatientRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        user_id: UUID,
        full_name: str,
        address: str,
        email: str,
        phone: str,
        age: int,
        sex: SexEnum,
    ) -> PatientProfile:
        profile = PatientProfile(
            user_id=user_id,
            full_name=full_name,
            address=address,
            email=email,
            phone=phone,
            age=age,
            sex=sex,
        )
        self.db.add(profile)
        self.db.flush()
        return profile

    def get_by_user_id(self, user_id: UUID) -> PatientProfile | None:
        return self.db.execute(
            select(PatientProfile).where(PatientProfile.user_id == user_id)
        ).scalar_one_or_none()

    def get_by_email(self, email: str) -> PatientProfile | None:
        return self.db.execute(
            select(PatientProfile).where(PatientProfile.email == email)
        ).scalar_one_or_none()

    def list_all(self) -> list[PatientProfile]:
        return list(self.db.execute(select(PatientProfile).order_by(PatientProfile.full_name)).scalars())

    def delete(self, profile: PatientProfile) -> None:
        self.db.delete(profile)
