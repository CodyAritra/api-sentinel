"""REST API routes for in-app notifications."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.notification import NotificationRead, NotificationUpdate
from app.services import notification_service

router = APIRouter(prefix="/api/v1/notifications", tags=["Notifications"])


@router.get("", response_model=PaginatedResponse[NotificationRead])
def list_notifications_route(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    is_read: bool | None = Query(default=None),
    db: Session = Depends(get_db),
) -> PaginatedResponse[NotificationRead]:
    """List in-app incident and recovery notifications."""
    items, total = notification_service.list_notifications(
        db, limit=limit, offset=offset, is_read=is_read
    )
    return PaginatedResponse(
        items=[NotificationRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.patch("/{notification_id}", response_model=NotificationRead)
def update_notification_route(
    notification_id: int,
    payload: NotificationUpdate,
    db: Session = Depends(get_db),
) -> NotificationRead:
    """Update notification read status."""
    notification = notification_service.update_notification(db, notification_id, payload)
    return NotificationRead.model_validate(notification)
