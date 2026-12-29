"""Pydantic schemas for Incident resources."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class IncidentRead(BaseModel):
    """Serialized representation of a service incident."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    endpoint_id: int
    endpoint_name: str | None = None
    endpoint_url: str | None = None
    status: str
    failure_count: int
    summary: str
    started_at: datetime
    resolved_at: datetime | None
    duration_seconds: float | None = None
