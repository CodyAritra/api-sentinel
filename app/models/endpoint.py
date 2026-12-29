"""MonitoredEndpoint ORM model."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, Float, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UTCDateTime, utc_now

if TYPE_CHECKING:
    from app.models.check_result import CheckResult
    from app.models.incident import Incident
    from app.models.notification import Notification


class EndpointStatus(StrEnum):
    """Operational status of a monitored endpoint."""

    UNKNOWN = "unknown"
    OPERATIONAL = "operational"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"


class MonitoredEndpoint(Base):
    """Represents an external HTTP/HTTPS endpoint registered for monitoring."""

    __tablename__ = "monitored_endpoints"
    __table_args__ = (
        CheckConstraint("check_interval >= 10", name="check_interval_min"),
        CheckConstraint("timeout_seconds >= 1.0", name="timeout_seconds_min"),
        CheckConstraint("consecutive_failures >= 0", name="consecutive_failures_non_neg"),
        Index("ix_monitored_endpoints_active_status", "is_active", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    check_interval: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    timeout_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=10.0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=EndpointStatus.UNKNOWN.value, index=True
    )
    consecutive_failures: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_checked_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utc_now, onupdate=utc_now
    )

    check_results: Mapped[list[CheckResult]] = relationship(
        back_populates="endpoint", cascade="all, delete-orphan", passive_deletes=True
    )
    incidents: Mapped[list[Incident]] = relationship(
        back_populates="endpoint", cascade="all, delete-orphan", passive_deletes=True
    )
    notifications: Mapped[list[Notification]] = relationship(
        back_populates="endpoint", cascade="all, delete-orphan", passive_deletes=True
    )
