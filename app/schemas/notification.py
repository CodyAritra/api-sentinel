"""Pydantic schemas for Notification resources."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationRead(BaseModel):
    """Serialized representation of an in-app notification."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    endpoint_id: int
    incident_id: int | None
    event_type: str
    title: str
    message: str
    is_read: bool
    created_at: datetime


class NotificationUpdate(BaseModel):
    """Payload to update notification read state."""

    is_read: bool
