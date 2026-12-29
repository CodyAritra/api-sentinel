"""Notification creation, listing, and read-state management."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models import Notification
from app.schemas.notification import NotificationUpdate


def create_notification(
    db: Session,
    *,
    endpoint_id: int,
    incident_id: int | None,
    event_type: str,
    title: str,
    message: str,
) -> Notification:
    """Stage a new Notification on the current database session."""
    notification = Notification(
        endpoint_id=endpoint_id,
        incident_id=incident_id,
        event_type=event_type,
        title=title,
        message=message,
    )
    db.add(notification)
    return notification


def list_notifications(
    db: Session,
    *,
    limit: int = 50,
    offset: int = 0,
    is_read: bool | None = None,
) -> tuple[list[Notification], int]:
    """Return paginated notifications and total matching count."""
    filters = []
    if is_read is not None:
        filters.append(Notification.is_read == is_read)

    total = db.scalar(select(func.count(Notification.id)).where(*filters)) or 0
    stmt = (
        select(Notification)
        .where(*filters)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(limit)
        .offset(offset)
    )
    items = list(db.scalars(stmt).all())
    return items, total


def update_notification(
    db: Session, notification_id: int, payload: NotificationUpdate
) -> Notification:
    """Mark a notification as read or unread."""
    notification = db.get(Notification, notification_id)
    if notification is None:
        raise NotFoundError(f"Notification {notification_id} not found.")

    notification.is_read = payload.is_read
    db.commit()
    db.refresh(notification)
    return notification
