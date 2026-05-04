from uuid import UUID

from sqlalchemy.orm import Session

from app.repositories.notification_repository import NotificationRepository
from app.schemas.notification import NotificationResponse
from app.services.mappers import to_notification_response


class NotificationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.notification_repo = NotificationRepository(db)

    def list_notifications(self, user_id: UUID) -> list[NotificationResponse]:
        notifications = self.notification_repo.list_for_user(user_id)
        return [to_notification_response(item) for item in notifications]

    def mark_as_read(self, user_id: UUID, notification_id: UUID) -> NotificationResponse:
        notification = self.notification_repo.get_by_id(notification_id)
        if not notification or notification.user_id != user_id:
            raise ValueError("Notificacion no encontrada")
        notification.is_read = True
        self.db.commit()
        self.db.refresh(notification)
        return to_notification_response(notification)
