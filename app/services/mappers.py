from app.models.appointment import Appointment
from app.models.clinical_record import ClinicalRecord
from app.models.notification import Notification
from app.models.patient import PatientProfile
from app.models.user import User
from app.schemas.appointment import AppointmentResponse
from app.schemas.clinical import ClinicalRecordResponse
from app.schemas.notification import NotificationResponse
from app.schemas.patient import PatientResponse


def to_patient_response(profile: PatientProfile, user: User) -> PatientResponse:
    return PatientResponse(
        user_id=user.id,
        username=user.username,
        full_name=profile.full_name,
        address=profile.address,
        email=profile.email,
        phone=profile.phone,
        age=profile.age,
        sex=profile.sex,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


def to_appointment_response(
    appointment: Appointment,
    patient_name: str,
) -> AppointmentResponse:
    return AppointmentResponse(
        id=appointment.id,
        patient_id=appointment.patient_id,
        patient_name=patient_name,
        doctor_id=appointment.doctor_id,
        appointment_date=appointment.appointment_date,
        appointment_time=appointment.appointment_time,
        reason=appointment.reason,
        status=appointment.status,
        created_at=appointment.created_at,
        updated_at=appointment.updated_at,
    )


def to_clinical_response(record: ClinicalRecord, data: dict) -> ClinicalRecordResponse:
    return ClinicalRecordResponse(
        id=record.id,
        patient_id=record.patient_id,
        doctor_id=record.doctor_id,
        appointment_id=record.appointment_id,
        temperature_c=data["temperature_c"],
        weight_kg=data["weight_kg"],
        height_cm=data["height_cm"],
        blood_pressure=data["blood_pressure"],
        diagnosis=data["diagnosis"],
        lab_results=data.get("lab_results"),
        prescriptions=data.get("prescriptions"),
        notes=data.get("notes"),
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def to_notification_response(notification: Notification) -> NotificationResponse:
    return NotificationResponse(
        id=notification.id,
        title=notification.title,
        message=notification.message,
        is_read=notification.is_read,
        created_at=notification.created_at,
    )
