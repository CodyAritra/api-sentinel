"""SSRF protection and URL/DNS validation utilities.

Security limitations:
    Pre-flight DNS validation + pre-request revalidation significantly reduce
    SSRF risk, but because HTTPX performs its own socket connection by hostname,
    a narrow TOCTOU (DNS rebinding) window remains unless connections are pinned
    to a validated IP with custom SNI/Host handling. This is documented for v1.
"""

import ipaddress
import socket
from urllib.parse import urlparse, urlunparse

from app.core.exceptions import SecurityValidationError

ALLOWED_SCHEMES = {"http", "https"}
BLOCKED_HOSTNAMES = {"localhost", "localhost.localdomain", "ip6-localhost", "ip6-loopback"}
CGNAT_NETWORK = ipaddress.IPv4Network("100.64.0.0/10")


def is_ip_disallowed(ip_str: str) -> bool:
    """Return True if the IP address is loopback, private, link-local, reserved, or multicast."""
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True

    if (
        ip.is_loopback
        or ip.is_private
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    ):
        return True

    if isinstance(ip, ipaddress.IPv4Address) and ip in CGNAT_NETWORK:
        return True

    return not ip.is_global


def normalize_and_validate_url_syntax(raw_url: str) -> tuple[str, str, int]:
    """Validate URL scheme, host, and port; return (normalized_url, hostname, port)."""
    candidate = raw_url.strip()
    if not candidate:
        raise SecurityValidationError("URL must not be empty.")

    parsed = urlparse(candidate)
    scheme = parsed.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise SecurityValidationError("Only HTTP and HTTPS URLs are allowed.")

    if parsed.username or parsed.password:
        raise SecurityValidationError("URLs containing embedded credentials are not allowed.")

    hostname = (parsed.hostname or "").strip().lower().rstrip(".")
    if not hostname:
        raise SecurityValidationError("URL must include a valid hostname.")

    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".localhost"):
        raise SecurityValidationError("Localhost targets are not allowed.")

    try:
        port = parsed.port
    except ValueError as exc:
        raise SecurityValidationError("URL contains an invalid port number.") from exc

    effective_port = port or (443 if scheme == "https" else 80)

    # Reject literal disallowed IPs immediately before DNS resolution
    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        if is_ip_disallowed(hostname):
            raise SecurityValidationError(
                "Target IP address is private, loopback, link-local, or reserved."
            )

    normalized = urlunparse(
        (
            scheme,
            parsed.netloc,
            parsed.path or "/",
            parsed.params,
            parsed.query,
            "",
        )
    )
    return normalized, hostname, effective_port


def resolve_and_validate_host(hostname: str, port: int) -> list[str]:
    """Resolve hostname via DNS and ensure every returned IP is publicly routable."""
    # If hostname is already a public IP literal, validate and return it
    try:
        ip_obj = ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        if is_ip_disallowed(str(ip_obj)):
            raise SecurityValidationError(
                "Target IP address is private, loopback, link-local, or reserved."
            )
        return [str(ip_obj)]

    try:
        addr_info = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise SecurityValidationError(f"DNS resolution failed for host '{hostname}'.") from exc

    resolved_ips: list[str] = []
    for _family, _socktype, _proto, _canonname, sockaddr in addr_info:
        ip_str = str(sockaddr[0]).split("%")[0]
        if is_ip_disallowed(ip_str):
            raise SecurityValidationError(
                f"Resolved IP address '{ip_str}' is not allowed by security policy."
            )
        if ip_str not in resolved_ips:
            resolved_ips.append(ip_str)

    if not resolved_ips:
        raise SecurityValidationError(f"No valid IP addresses resolved for host '{hostname}'.")

    return resolved_ips


def validate_target_url(raw_url: str, *, resolve_dns: bool = True) -> str:
    """Validate URL syntax and (optionally) DNS resolution against SSRF rules."""
    normalized, hostname, port = normalize_and_validate_url_syntax(raw_url)
    if resolve_dns:
        resolve_and_validate_host(hostname, port)
    return normalized


def sanitize_error_message(message: str, max_length: int = 240) -> str:
    """Sanitize and truncate error messages so internals are never leaked."""
    cleaned = " ".join(message.strip().split())
    if len(cleaned) > max_length:
        return f"{cleaned[: max_length - 3]}..."
    return cleaned
