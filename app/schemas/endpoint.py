"""Pydantic schemas for MonitoredEndpoint resources."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EndpointCreate(BaseModel):
    """Payload to register a new monitored endpoint."""

    name: str = Field(min_length=1, max_length=120)
    url: str = Field(min_length=1, max_length=2048)
    description: str | None = Field(default=None, max_length=1000)
    check_interval: int = Field(default=60, ge=10, le=86400)
    timeout_seconds: float = Field(default=10.0, ge=1.0, le=60.0)
    is_active: bool = Field(default=True)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Name must not be blank.")
        return cleaned

    @field_validator("description")
    @classmethod
    def strip_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class EndpointUpdate(BaseModel):
    """Payload to update an existing monitored endpoint."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    url: str | None = Field(default=None, min_length=1, max_length=2048)
    description: str | None = Field(default=None, max_length=1000)
    check_interval: int | None = Field(default=None, ge=10, le=86400)
    timeout_seconds: float | None = Field(default=None, ge=1.0, le=60.0)
    is_active: bool | None = Field(default=None)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Name must not be blank.")
        return cleaned


class EndpointRead(BaseModel):
    """Serialized representation of a monitored endpoint."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    url: str
    description: str | None
    check_interval: int
    timeout_seconds: float
    is_active: bool
    status: str
    consecutive_failures: int
    last_checked_at: datetime | None
    created_at: datetime
    updated_at: datetime
