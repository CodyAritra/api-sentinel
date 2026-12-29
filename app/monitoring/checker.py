"""Asynchronous HTTPX endpoint health checker with SSRF re-validation."""

import socket
import time
from dataclasses import dataclass

import httpx

from app.core.exceptions import SecurityValidationError
from app.core.security import sanitize_error_message, validate_target_url


@dataclass(frozen=True, slots=True)
class CheckOutcome:
    """Normalized result of a single HTTP health check."""

    is_success: bool
    status_code: int | None
    response_time_ms: float | None
    error_type: str | None = None
    error_message: str | None = None


def _is_dns_error(exc: BaseException) -> bool:
    """Walk exception cause/context chain to detect DNS resolution errors."""
    current: BaseException | None = exc
    while current is not None:
        if isinstance(current, socket.gaierror):
            return True
        if "dns resolution failed" in str(current).lower():
            return True
        current = current.__cause__ or current.__context__
    return False


async def perform_http_check(
    url: str,
    timeout_seconds: float,
    *,
    client: httpx.AsyncClient | None = None,
    validate_dns: bool = True,
) -> CheckOutcome:
    """Execute a non-redirecting HTTP GET check without downloading the full body."""
    try:
        validated_url = validate_target_url(url, resolve_dns=validate_dns)
    except SecurityValidationError as exc:
        err_type = "dns_error" if _is_dns_error(exc) else "ssrf_blocked"
        return CheckOutcome(
            is_success=False,
            status_code=None,
            response_time_ms=None,
            error_type=err_type,
            error_message=sanitize_error_message(exc.message),
        )

    owns_client = client is None
    active_client = client or httpx.AsyncClient(
        follow_redirects=False,
        timeout=httpx.Timeout(timeout_seconds),
        headers={"User-Agent": "API-Sentinel/1.0 (+health-monitor)"},
    )

    start = time.perf_counter()
    try:
        async with active_client.stream(
            "GET",
            validated_url,
            timeout=timeout_seconds,
            follow_redirects=False,
        ) as response:
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            status_code = response.status_code

        if 200 <= status_code < 400:
            return CheckOutcome(
                is_success=True,
                status_code=status_code,
                response_time_ms=elapsed_ms,
            )

        return CheckOutcome(
            is_success=False,
            status_code=status_code,
            response_time_ms=elapsed_ms,
            error_type="http_error",
            error_message=f"Unexpected HTTP status {status_code}.",
        )
    except httpx.TimeoutException:
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        return CheckOutcome(
            is_success=False,
            status_code=None,
            response_time_ms=elapsed_ms,
            error_type="timeout",
            error_message=f"Request timed out after {timeout_seconds:.1f}s.",
        )
    except httpx.ConnectError as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        err_type = "dns_error" if _is_dns_error(exc) else "connection_error"
        msg = (
            "DNS resolution failed while connecting."
            if err_type == "dns_error"
            else "Failed to establish connection to target host."
        )
        return CheckOutcome(
            is_success=False,
            status_code=None,
            response_time_ms=elapsed_ms,
            error_type=err_type,
            error_message=msg,
        )
    except httpx.RequestError as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        return CheckOutcome(
            is_success=False,
            status_code=None,
            response_time_ms=elapsed_ms,
            error_type="request_error",
            error_message=sanitize_error_message(f"Request error: {exc.__class__.__name__}"),
        )
    finally:
        if owns_client:
            await active_client.aclose()
