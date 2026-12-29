"""Unit tests for the asynchronous HTTPX monitoring checker."""

import socket

import httpx
import pytest

from app.monitoring.checker import perform_http_check


@pytest.mark.anyio
async def test_check_success_200(mock_public_dns: None) -> None:
    transport = httpx.MockTransport(lambda _req: httpx.Response(200, text="ok"))
    async with httpx.AsyncClient(transport=transport) as client:
        outcome = await perform_http_check("https://api.example.com/health", 5.0, client=client)

    assert outcome.is_success is True
    assert outcome.status_code == 200
    assert outcome.response_time_ms is not None
    assert outcome.error_type is None


@pytest.mark.anyio
async def test_check_http_error_503(mock_public_dns: None) -> None:
    transport = httpx.MockTransport(lambda _req: httpx.Response(503, text="unavailable"))
    async with httpx.AsyncClient(transport=transport) as client:
        outcome = await perform_http_check("https://api.example.com/health", 5.0, client=client)

    assert outcome.is_success is False
    assert outcome.status_code == 503
    assert outcome.error_type == "http_error"


@pytest.mark.anyio
async def test_check_does_not_follow_redirects(mock_public_dns: None) -> None:
    seen_urls: list[str] = []

    def _handler(req: httpx.Request) -> httpx.Response:
        seen_urls.append(str(req.url))
        return httpx.Response(302, headers={"Location": "http://127.0.0.1/secret"})

    transport = httpx.MockTransport(_handler)
    async with httpx.AsyncClient(transport=transport, follow_redirects=False) as client:
        outcome = await perform_http_check("https://api.example.com/redir", 5.0, client=client)

    assert seen_urls == ["https://api.example.com/redir"]
    assert outcome.status_code == 302
    assert outcome.is_success is True


@pytest.mark.anyio
async def test_check_timeout(mock_public_dns: None) -> None:
    def _handler(req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=req)

    transport = httpx.MockTransport(_handler)
    async with httpx.AsyncClient(transport=transport) as client:
        outcome = await perform_http_check("https://api.example.com/slow", 2.0, client=client)

    assert outcome.is_success is False
    assert outcome.error_type == "timeout"


@pytest.mark.anyio
async def test_check_connection_error(mock_public_dns: None) -> None:
    def _handler(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=req)

    transport = httpx.MockTransport(_handler)
    async with httpx.AsyncClient(transport=transport) as client:
        outcome = await perform_http_check("https://api.example.com/down", 5.0, client=client)

    assert outcome.is_success is False
    assert outcome.error_type == "connection_error"


@pytest.mark.anyio
async def test_check_dns_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail_getaddrinfo(*_args, **_kwargs):
        raise socket.gaierror("DNS failed")

    monkeypatch.setattr(socket, "getaddrinfo", _fail_getaddrinfo)
    outcome = await perform_http_check("https://missing.example.invalid", 5.0)

    assert outcome.is_success is False
    assert outcome.error_type == "dns_error"


@pytest.mark.anyio
async def test_check_rejects_private_ip_without_request() -> None:
    outcome = await perform_http_check("http://192.168.1.50/internal", 5.0)

    assert outcome.is_success is False
    assert outcome.error_type == "ssrf_blocked"
