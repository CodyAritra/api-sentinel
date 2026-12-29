"""Unit tests for SSRF protection and URL/DNS validation."""

import socket

import pytest

from app.core.exceptions import SecurityValidationError
from app.core.security import is_ip_disallowed, validate_target_url


@pytest.mark.parametrize(
    "ip_str",
    [
        "127.0.0.1",
        "10.0.0.1",
        "172.16.5.4",
        "192.168.1.10",
        "169.254.169.254",
        "100.64.0.1",
        "224.0.0.1",
        "0.0.0.0",
        "::1",
        "fe80::1",
        "fc00::1",
    ],
)
def test_disallowed_ips_rejected(ip_str: str) -> None:
    assert is_ip_disallowed(ip_str) is True


def test_public_ip_allowed() -> None:
    assert is_ip_disallowed("93.184.216.34") is False


@pytest.mark.parametrize(
    "bad_url",
    [
        "ftp://example.com",
        "file:///etc/passwd",
        "http://localhost:8000/health",
        "https://sub.localhost/api",
        "http://127.0.0.1/status",
        "http://192.168.1.1/admin",
        "http://169.254.169.254/latest/meta-data/",
        "https://user:pass@example.com",
        "not-a-url",
    ],
)
def test_validate_target_url_rejects_unsafe_inputs(bad_url: str) -> None:
    with pytest.raises(SecurityValidationError):
        validate_target_url(bad_url, resolve_dns=False)


def test_dns_resolving_to_private_ip_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fake_getaddrinfo(*_args, **_kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.5", 443))]

    monkeypatch.setattr(socket, "getaddrinfo", _fake_getaddrinfo)
    with pytest.raises(SecurityValidationError):
        validate_target_url("https://internal-alias.example.com", resolve_dns=True)


def test_dns_failure_raises_security_validation_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail_getaddrinfo(*_args, **_kwargs):
        raise socket.gaierror("Name or service not known")

    monkeypatch.setattr(socket, "getaddrinfo", _fail_getaddrinfo)
    with pytest.raises(SecurityValidationError, match="DNS resolution failed"):
        validate_target_url("https://nonexistent.invalid", resolve_dns=True)
