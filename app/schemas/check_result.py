"""Pydantic schemas for CheckResult resources."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CheckResultRead(BaseModel):
    """Serialized representation of a single endpoint check result."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    endpoint_id: int
    is_success: bool
    status_code: int | None
    response_time_ms: float | None
    error_type: str | None
    error_message: str | None
    checked_at: datetime
