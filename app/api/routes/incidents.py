"""REST API routes for Incident management."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.incident import IncidentRead
from app.services import incident_service

router = APIRouter(prefix="/api/v1/incidents", tags=["Incidents"])


@router.get("", response_model=PaginatedResponse[IncidentRead])
def list_incidents_route(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    incident_status: str | None = Query(default=None, alias="status"),
    endpoint_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> PaginatedResponse[IncidentRead]:
    """List incidents filtered by status or endpoint."""
    items, total = incident_service.list_incidents(
        db,
        limit=limit,
        offset=offset,
        status=incident_status,
        endpoint_id=endpoint_id,
    )
    return PaginatedResponse(items=items, total=total, limit=limit, offset=offset)


@router.get("/{incident_id}", response_model=IncidentRead)
def get_incident_route(
    incident_id: int,
    db: Session = Depends(get_db),
) -> IncidentRead:
    """Retrieve details for a single incident."""
    return incident_service.get_incident(db, incident_id)
