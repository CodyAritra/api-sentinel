"""REST API routes for endpoint check history and on-demand checks."""

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.dependencies import get_db
from app.monitoring.scheduler import monitoring_scheduler
from app.schemas.check_result import CheckResultRead
from app.schemas.common import PaginatedResponse
from app.services import endpoint_service

router = APIRouter(prefix="/api/v1/endpoints", tags=["Checks"])


@router.get("/{endpoint_id}/checks", response_model=PaginatedResponse[CheckResultRead])
def list_endpoint_checks_route(
    endpoint_id: int,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> PaginatedResponse[CheckResultRead]:
    """Retrieve historical check results for an endpoint."""
    items, total = endpoint_service.list_endpoint_checks(
        db, endpoint_id, limit=limit, offset=offset
    )
    return PaginatedResponse(
        items=[CheckResultRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/{endpoint_id}/check", response_model=CheckResultRead)
async def trigger_endpoint_check_route(
    endpoint_id: int,
    request: Request,
    db: Session = Depends(get_db),
) -> CheckResultRead:
    """Trigger an immediate health check for the specified endpoint."""
    endpoint_service.get_endpoint(db, endpoint_id)
    scheduler = getattr(request.app.state, "scheduler", monitoring_scheduler)
    result = await scheduler.check_endpoint_by_id(endpoint_id)
    if result is None:
        raise ConflictError("A health check for this endpoint is already in progress.")
    return CheckResultRead.model_validate(result)
