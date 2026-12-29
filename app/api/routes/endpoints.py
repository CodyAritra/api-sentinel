"""REST API routes for MonitoredEndpoint CRUD."""

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.endpoint import EndpointCreate, EndpointRead, EndpointUpdate
from app.services import endpoint_service

router = APIRouter(prefix="/api/v1/endpoints", tags=["Endpoints"])


@router.get("", response_model=PaginatedResponse[EndpointRead])
def list_endpoints_route(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    is_active: bool | None = Query(default=None),
    endpoint_status: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> PaginatedResponse[EndpointRead]:
    """List registered endpoints with optional filtering and pagination."""
    items, total = endpoint_service.list_endpoints(
        db,
        limit=limit,
        offset=offset,
        is_active=is_active,
        status=endpoint_status,
    )
    return PaginatedResponse(
        items=[EndpointRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=EndpointRead, status_code=status.HTTP_201_CREATED)
def create_endpoint_route(
    payload: EndpointCreate,
    db: Session = Depends(get_db),
) -> EndpointRead:
    """Register a new external endpoint for monitoring."""
    endpoint = endpoint_service.create_endpoint(db, payload)
    return EndpointRead.model_validate(endpoint)


@router.get("/{endpoint_id}", response_model=EndpointRead)
def get_endpoint_route(
    endpoint_id: int,
    db: Session = Depends(get_db),
) -> EndpointRead:
    """Retrieve details for a single monitored endpoint."""
    endpoint = endpoint_service.get_endpoint(db, endpoint_id)
    return EndpointRead.model_validate(endpoint)


@router.patch("/{endpoint_id}", response_model=EndpointRead)
def update_endpoint_route(
    endpoint_id: int,
    payload: EndpointUpdate,
    db: Session = Depends(get_db),
) -> EndpointRead:
    """Update an existing monitored endpoint or toggle monitoring."""
    endpoint = endpoint_service.update_endpoint(db, endpoint_id, payload)
    return EndpointRead.model_validate(endpoint)


@router.delete("/{endpoint_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_endpoint_route(
    endpoint_id: int,
    db: Session = Depends(get_db),
) -> Response:
    """Delete a monitored endpoint and its associated history."""
    endpoint_service.delete_endpoint(db, endpoint_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
