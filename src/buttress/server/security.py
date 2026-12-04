"""Security controls, loopback verification, and sandbox boundaries for Buttress server.

Strictly protects the local HTTP API server against unauthorized cross-site requests (CSRF),
external remote access, and arbitrary filesystem traversal.
"""

from __future__ import annotations

import ipaddress
import re
import urllib.parse
from pathlib import Path
from typing import Optional

from buttress.domain.exceptions import SecurityTraversalError


def is_loopback_host(host: str) -> bool:
    """Return True if host is a loopback address or localhost."""
    if not host:
        return False
    host_clean = host.strip().lower()
    if host_clean in ("localhost", "127.0.0.1", "::1", "localhost.localdomain"):
        return True
    try:
        ip = ipaddress.ip_address(host_clean)
        return ip.is_loopback
    except ValueError:
        return False


def validate_origin(origin_header: Optional[str], allowed_host: str, allowed_port: int) -> bool:
    """Validate that incoming Origin header matches the local server authority.

    Guards against Cross-Site Request Forgery (CSRF) from malicious websites.
    """
    if origin_header is None:
        # Preserve the existing policy for requests without an Origin or Referer.
        return True
    if (
        not origin_header
        or any(char.isspace() or ord(char) < 0x20 or ord(char) == 0x7F for char in origin_header)
        or "?" in origin_header
        or "#" in origin_header
        or not 1 <= allowed_port <= 65535
        or not is_loopback_host(allowed_host)
    ):
        return False

    try:
        parsed = urllib.parse.urlsplit(origin_header)
        if (
            parsed.scheme.lower() != "http"
            or not parsed.netloc
            or parsed.path
            or parsed.query
            or parsed.fragment
            or parsed.username is not None
            or parsed.password is not None
            or parsed.netloc.endswith(":")
        ):
            return False

        origin_hostname = parsed.hostname
        if not origin_hostname or not is_loopback_host(origin_hostname):
            return False

        try:
            hosts_match = ipaddress.ip_address(origin_hostname) == ipaddress.ip_address(allowed_host)
        except ValueError:
            hosts_match = origin_hostname.casefold() == allowed_host.casefold()

        origin_port = parsed.port
        effective_port = origin_port if origin_port is not None else 80
        return hosts_match and effective_port == allowed_port
    except ValueError:
        return False


_HOSTNAME_LABEL_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$")


def _parse_valid_port(port_str: str) -> Optional[int]:
    """Parse an ASCII decimal port string in the valid TCP/UDP range 1..65535."""
    if not port_str or len(port_str) > 5 or not port_str.isascii() or not port_str.isdigit():
        return None
    port = int(port_str)
    if not 1 <= port <= 65535:
        return None
    return port


def _is_valid_hostname(hostname: str) -> bool:
    """Return True if hostname is a syntactically valid RFC 1123 hostname (<= 253 chars)."""
    if not hostname or len(hostname) > 253:
        return False
    return all(_HOSTNAME_LABEL_RE.match(label) is not None for label in hostname.split("."))


def validate_host(host_header: Optional[str], allowed_port: int) -> bool:
    """Validate that HTTP Host header is a strict loopback authority, mitigating DNS rebinding."""
    if host_header is None:
        return True
    if (
        not host_header
        or allowed_port < 0
        or allowed_port > 65535
        or any(char.isspace() or ord(char) < 0x20 or ord(char) == 0x7F for char in host_header)
        or any(ch in host_header for ch in ("@", "/", "\\", "?", "#", ";", ","))
    ):
        return False

    port: Optional[int] = None
    if host_header.startswith("["):
        close_idx = host_header.find("]")
        if close_idx == -1:
            return False
        host_part = host_header[1:close_idx]
        rest = host_header[close_idx + 1 :]
        if rest:
            if not rest.startswith(":"):
                return False
            port = _parse_valid_port(rest[1:])
            if port is None:
                return False
        try:
            ipv6 = ipaddress.IPv6Address(host_part)
        except ValueError:
            return False
        if ipv6.scope_id is not None or not ipv6.is_loopback:
            return False
    else:
        if "]" in host_header or host_header.count(":") > 1:
            return False
        if ":" in host_header:
            host_part, port_str = host_header.split(":", 1)
            port = _parse_valid_port(port_str)
            if port is None:
                return False
        else:
            host_part = host_header

        if not host_part:
            return False
        try:
            ipv4 = ipaddress.IPv4Address(host_part)
            if not ipv4.is_loopback:
                return False
        except ValueError:
            if not _is_valid_hostname(host_part) or not is_loopback_host(host_part):
                return False

    if allowed_port and port is not None and port != allowed_port:
        return False
    return True


def verify_sandbox_path(target_path: Path, project_root: Path) -> Path:
    """Ensure target path resides within project_root sandbox boundary.

    Raises SecurityTraversalError if target_path attempts to escape project_root.
    """
    resolved_root = project_root.resolve()
    resolved_target = target_path.resolve()
    try:
        resolved_target.relative_to(resolved_root)
        return resolved_target
    except ValueError as exc:
        raise SecurityTraversalError(
            path=str(target_path),
            base_dir=str(project_root),
            reason=f"Path '{target_path}' attempts to traverse outside project root '{project_root}'.",
        ) from exc
