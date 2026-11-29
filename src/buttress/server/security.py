"""Security controls, loopback verification, and sandbox boundaries for Buttress server.

Strictly protects the local HTTP API server against unauthorized cross-site requests (CSRF),
external remote access, and arbitrary filesystem traversal.
"""

from __future__ import annotations

import ipaddress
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
    if not origin_header:
        # Same-origin requests (e.g. GET navigation) frequently omit Origin
        return True

    try:
        parsed = urllib.parse.urlparse(origin_header)
        origin_hostname = parsed.hostname or ""
        origin_port = parsed.port or (443 if parsed.scheme == "https" else 80)

        # Origin must be loopback
        if not is_loopback_host(origin_hostname):
            return False

        # If allowed port is specified, verify port match
        if allowed_port and origin_port != allowed_port:
            return False

        return True
    except Exception:
        return False


def validate_host(host_header: Optional[str], allowed_port: int) -> bool:
    """Validate that HTTP Host header targets loopback authority, mitigating DNS rebinding."""
    if host_header is None:
        return True
    if not host_header.strip():
        return False
    try:
        parsed = urllib.parse.urlparse(f"http://{host_header.strip()}")
        hostname = parsed.hostname or ""
        if not is_loopback_host(hostname):
            return False
        if allowed_port and parsed.port is not None and parsed.port != allowed_port:
            return False
        return True
    except Exception:
        return False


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
