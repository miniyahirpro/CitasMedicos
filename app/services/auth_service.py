from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User, UserRole
from app.repositories.patient_repository import PatientRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import CurrentUserResponse, PatientRegisterRequest, TokenResponse


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.patient_repo = PatientRepository(db)

    def ensure_default_doctor(self) -> None:
        settings = get_settings()
        existing = self.user_repo.get_first_doctor()
        if existing:
            return
        doctor = self.user_repo.create(
            username=settings.doctor_username,
            password_hash=hash_password(settings.doctor_password),
            role=UserRole.doctor,
        )
        self.db.commit()
        self.db.refresh(doctor)

    def register_patient(self, payload: PatientRegisterRequest) -> CurrentUserResponse:
        if self.user_repo.get_by_username(payload.username):
            raise ValueError("El nombre de usuario ya existe")
        if self.patient_repo.get_by_email(payload.email):
            raise ValueError("El correo del paciente ya existe")
        try:
            user = self.user_repo.create(
                username=payload.username,
                password_hash=hash_password(payload.password),
                role=UserRole.patient,
            )
            self.patient_repo.create(
                user_id=user.id,
                full_name=payload.full_name,
                address=payload.address,
                email=payload.email,
                phone=payload.phone,
                age=payload.age,
                sex=payload.sex,
            )
            self.db.commit()
            self.db.refresh(user)
        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError("No fue posible registrar el paciente") from exc

        return CurrentUserResponse(id=user.id, username=user.username, role=user.role.value)

    def authenticate(self, username: str, password: str) -> User:
        user = self.user_repo.get_by_username(username)
        if not user or not verify_password(password, user.password_hash):
            raise ValueError("Credenciales invalidas")
        if not user.is_active:
            raise ValueError("Usuario desactivado")
        return user

    def issue_token(self, user: User) -> TokenResponse:
        settings = get_settings()
        expires_delta = timedelta(minutes=settings.access_token_expire_minutes)
        expires_at = datetime.now(timezone.utc) + expires_delta
        token = create_access_token(subject=str(user.id), role=user.role.value, expires_delta=expires_delta)
        return TokenResponse(access_token=token, expires_at=expires_at)
