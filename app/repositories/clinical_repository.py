from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.clinical_record import ClinicalRecord


class ClinicalRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, record: ClinicalRecord) -> ClinicalRecord:
        self.db.add(record)
        self.db.flush()
        return record

    def list_by_patient(self, patient_id: UUID) -> list[ClinicalRecord]:
        stmt = (
            select(ClinicalRecord)
            .where(ClinicalRecord.patient_id == patient_id)
            .order_by(ClinicalRecord.created_at.desc())
        )
        return list(self.db.execute(stmt).scalars())
