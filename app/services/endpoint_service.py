"""CRUD and query operations for MonitoredEndpoint and its CheckResults."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.core.security import validate_target_url
from app.models import CheckResult, MonitoredEndpoint
from app.schemas.endpoint import EndpointCreate, EndpointUpdate


def get_endpoint(db: Session, endpoint_id: int) -> MonitoredEndpoint:
    """Fetch a single MonitoredEndpoint by ID or raise NotFoundError."""
    endpoint = db.get(MonitoredEndpoint, endpoint_id)
    if endpoint is None:
        raise NotFoundError(f"Endpoint {endpoint_id} not found.")
    return endpoint


def list_endpoints(
    db: Session,
    *,
    limit: int = 50,
    offset: int = 0,
    is_active: bool | None = None,
    status: str | None = None,
) -> tuple[list[MonitoredEndpoint], int]:
    """Return paginated endpoints and total matching count."""
    filters = []
    if is_active is not None:
        filters.append(MonitoredEndpoint.is_active == is_active)
    if status is not None:
        filters.append(MonitoredEndpoint.status == status)

    count_stmt = select(func.count(MonitoredEndpoint.id)).where(*filters)
    total = db.scalar(count_stmt) or 0

    stmt = (
        select(MonitoredEndpoint)
        .where(*filters)
        .order_by(MonitoredEndpoint.created_at.desc(), MonitoredEndpoint.id.desc())
        .limit(limit)
        .offset(offset)
    )
    items = list(db.scalars(stmt).all())
    return items, total


def create_endpoint(
    db: Session,
    payload: EndpointCreate,
    *,
    resolve_dns: bool = True,
) -> MonitoredEndpoint:
    """Validate and create a new MonitoredEndpoint."""
    normalized_url = validate_target_url(payload.url, resolve_dns=resolve_dns)

    existing = db.scalar(select(MonitoredEndpoint).where(MonitoredEndpoint.url == normalized_url))
    if existing is not None:
        raise ConflictError(f"An endpoint with URL '{normalized_url}' is already registered.")

    endpoint = MonitoredEndpoint(
        name=payload.name,
        url=normalized_url,
        description=payload.description,
        check_interval=payload.check_interval,
        timeout_seconds=payload.timeout_seconds,
        is_active=payload.is_active,
    )
    db.add(endpoint)
    db.commit()
    db.refresh(endpoint)
    return endpoint


def update_endpoint(
    db: Session,
    endpoint_id: int,
    payload: EndpointUpdate,
    *,
    resolve_dns: bool = True,
) -> MonitoredEndpoint:
    """Update fields on an existing MonitoredEndpoint."""
    endpoint = get_endpoint(db, endpoint_id)
    update_data = payload.model_dump(exclude_unset=True)

    if "url" in update_data and update_data["url"] is not None:
        normalized_url = validate_target_url(update_data["url"], resolve_dns=resolve_dns)
        duplicate = db.scalar(
            select(MonitoredEndpoint).where(
                MonitoredEndpoint.url == normalized_url,
                MonitoredEndpoint.id != endpoint_id,
            )
        )
        if duplicate is not None:
            raise ConflictError(f"An endpoint with URL '{normalized_url}' is already registered.")
        update_data["url"] = normalized_url

    for field, value in update_data.items():
        setattr(endpoint, field, value)

    db.commit()
    db.refresh(endpoint)
    return endpoint


def delete_endpoint(db: Session, endpoint_id: int) -> None:
    """Delete a MonitoredEndpoint and its cascaded history."""
    endpoint = get_endpoint(db, endpoint_id)
    db.delete(endpoint)
    db.commit()


def list_endpoint_checks(
    db: Session,
    endpoint_id: int,
    *,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[CheckResult], int]:
    """Return paginated CheckResult rows for a given endpoint."""
    get_endpoint(db, endpoint_id)

    total = (
        db.scalar(select(func.count(CheckResult.id)).where(CheckResult.endpoint_id == endpoint_id))
        or 0
    )
    stmt = (
        select(CheckResult)
        .where(CheckResult.endpoint_id == endpoint_id)
        .order_by(CheckResult.checked_at.desc(), CheckResult.id.desc())
        .limit(limit)
        .offset(offset)
    )
    items = list(db.scalars(stmt).all())
    return items, total
