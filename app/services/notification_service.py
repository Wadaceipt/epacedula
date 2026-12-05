from app.extensions import db
from app.models import Notification, utcnow


class NotificationService:
    @staticmethod
    def create(user_id, title, message, category="INFO", action_url=None):
        item = Notification(
            user_id=user_id,
            title=title,
            message=message,
            category=category,
            action_url=action_url,
        )
        db.session.add(item)
        return item

    @staticmethod
    def mark_read(notification, user_id):
        if notification.user_id != user_id:
            raise PermissionError("Notification does not belong to this user")
        notification.is_read = True
        notification.read_at = utcnow()
        return notification
