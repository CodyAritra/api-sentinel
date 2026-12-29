"""Server-rendered Jinja2 HTML page routes."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

TEMPLATES_DIR = Path(__file__).resolve().parents[2] / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

router = APIRouter(include_in_schema=False)


@router.get("/", response_class=HTMLResponse)
def dashboard_page(request: Request) -> HTMLResponse:
    """Render the Overview Dashboard page."""
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {"active_page": "dashboard", "page_title": "Overview Dashboard"},
    )


@router.get("/endpoints", response_class=HTMLResponse)
def endpoints_page(request: Request) -> HTMLResponse:
    """Render the Endpoint Management page."""
    return templates.TemplateResponse(
        request,
        "endpoints.html",
        {"active_page": "endpoints", "page_title": "Endpoints"},
    )


@router.get("/endpoints/{endpoint_id}", response_class=HTMLResponse)
def endpoint_detail_page(request: Request, endpoint_id: int) -> HTMLResponse:
    """Render the Endpoint Details page."""
    return templates.TemplateResponse(
        request,
        "endpoint_detail.html",
        {
            "active_page": "endpoints",
            "page_title": f"Endpoint #{endpoint_id}",
            "endpoint_id": endpoint_id,
        },
    )


@router.get("/incidents", response_class=HTMLResponse)
def incidents_page(request: Request) -> HTMLResponse:
    """Render the Incident Management page."""
    return templates.TemplateResponse(
        request,
        "incidents.html",
        {"active_page": "incidents", "page_title": "Incidents"},
    )


@router.get("/analytics", response_class=HTMLResponse)
def analytics_page(request: Request) -> HTMLResponse:
    """Render the Analytics page."""
    return templates.TemplateResponse(
        request,
        "analytics.html",
        {"active_page": "analytics", "page_title": "Analytics"},
    )


@router.get("/notifications", response_class=HTMLResponse)
def notifications_page(request: Request) -> HTMLResponse:
    """Render the Notifications page."""
    return templates.TemplateResponse(
        request,
        "notifications.html",
        {"active_page": "notifications", "page_title": "Notifications"},
    )
