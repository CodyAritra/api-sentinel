"""Incident ORM model."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, UTCDateTime, utc_now

if TYPE_CHECKING:
    from app.models.endpoint import MonitoredEndpoint
    from app.models.notification import Notification


class IncidentStatus(StrEnum):
    """Lifecycle status of an incident."""

    ACTIVE = "active"
    RESOLVED = "resolved"


class Incident(Base):
    """Represents a service availability incident detected for an endpoint."""

    __tablename__ = "incidents"
    __table_args__ = (
        CheckConstraint("failure_count >= 1", name="failure_count_min"),
        Index("ix_incidents_endpoint_status", "endpoint_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    endpoint_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("monitored_endpoints.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=IncidentStatus.ACTIVE.value, index=True
    )
    failure_count: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), nullable=False, default=utc_now, index=True
    )
    resolved_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)

    endpoint: Mapped[MonitoredEndpoint] = relationship(back_populates="incidents")
    notifications: Mapped[list[Notification]] = relationship(
        back_populates="incident", cascade="all, delete-orphan", passive_deletes=True
    )
