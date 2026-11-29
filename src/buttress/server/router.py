"""HTTP route registration, parameter extraction, and request dispatching."""

from __future__ import annotations

import json
import re
import urllib.parse
from dataclasses import dataclass, field
from typing import Any, Callable, Optional


@dataclass
class Request:
    """Encapsulates an incoming HTTP request."""

    method: str
    path: str
    query_params: dict[str, list[str]]
    headers: dict[str, str]
    body_bytes: bytes
    path_params: dict[str, str] = field(default_factory=dict)

    def json(self) -> Any:
        """Parse body as JSON."""
        if not self.body_bytes:
            return None
        return json.loads(self.body_bytes.decode("utf-8"))

    def query_param(self, name: str, default: Optional[str] = None) -> Optional[str]:
        """Get single query parameter value."""
        values = self.query_params.get(name)
        if isinstance(values, str):
            return values
        if values and len(values) > 0:
            return values[0]
        return default


@dataclass
class Response:
    """Encapsulates an outgoing HTTP response."""

    status_code: int
    content_type: str
    body: bytes
    headers: dict[str, str]


def json_response(data: Any, status_code: int = 200, headers: Optional[dict[str, str]] = None) -> Response:
    """Construct a JSON response."""
    hdrs = {"Content-Type": "application/json; charset=utf-8"}
    if headers:
        hdrs.update(headers)
    body = json.dumps(data, indent=2, default=str).encode("utf-8")
    return Response(
        status_code=status_code,
        content_type="application/json; charset=utf-8",
        body=body,
        headers=hdrs,
    )


def text_response(text: str, status_code: int = 200, content_type: str = "text/plain; charset=utf-8") -> Response:
    """Construct a plain text response."""
    return Response(
        status_code=status_code,
        content_type=content_type,
        body=text.encode("utf-8"),
        headers={"Content-Type": content_type},
    )


def error_response(message: str, status_code: int = 400, code: Optional[str] = None) -> Response:
    """Construct a standardized error JSON response."""
    if code is None:
        if status_code == 404:
            code = "NOT_FOUND"
        elif status_code == 405:
            code = "METHOD_NOT_ALLOWED"
        elif status_code == 403:
            code = "FORBIDDEN"
        elif status_code >= 500:
            code = "INTERNAL_SERVER_ERROR"
        else:
            code = "BAD_REQUEST"
    return json_response({"error": {"code": code, "message": message}}, status_code=status_code)


RouteHandler = Callable[[Request], Response]


class Router:
    """Pattern-matching URL router."""

    def __init__(self) -> None:
        # List of (method, regex_pattern, param_names, handler)
        self._routes: list[tuple[str, re.Pattern[str], list[str], RouteHandler]] = []

    def add_route(self, method: str, pattern: str, handler: RouteHandler) -> None:
        """Register a route with curly-brace parameters like /api/v1/modules/{id}."""
        param_names: list[str] = []

        def replace_param(match: re.Match[str]) -> str:
            name = match.group(1)
            param_names.append(name)
            return r"([^/]+)"

        regex_pattern = re.sub(r"\{([a-zA-Z0-9_]+)\}", replace_param, pattern)
        compiled = re.compile(f"^{regex_pattern}$")
        self._routes.append((method.upper(), compiled, param_names, handler))

    def get(self, pattern: str) -> Callable[[RouteHandler], RouteHandler]:
        def decorator(handler: RouteHandler) -> RouteHandler:
            self.add_route("GET", pattern, handler)
            return handler

        return decorator

    def post(self, pattern: str) -> Callable[[RouteHandler], RouteHandler]:
        def decorator(handler: RouteHandler) -> RouteHandler:
            self.add_route("POST", pattern, handler)
            return handler

        return decorator

    def put(self, pattern: str) -> Callable[[RouteHandler], RouteHandler]:
        def decorator(handler: RouteHandler) -> RouteHandler:
            self.add_route("PUT", pattern, handler)
            return handler

        return decorator

    def delete(self, pattern: str) -> Callable[[RouteHandler], RouteHandler]:
        def decorator(handler: RouteHandler) -> RouteHandler:
            self.add_route("DELETE", pattern, handler)
            return handler

        return decorator

    def dispatch(self, request: Request) -> Optional[Response]:
        """Match request against registered routes and execute handler."""
        normalized_path = request.path.rstrip("/") if len(request.path) > 1 else request.path

        if request.method == "OPTIONS":
            req_origin = request.headers.get("Origin") or request.headers.get("origin")
            preflight_headers = {
                "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type, Authorization, Origin",
                "Vary": "Origin",
            }
            if req_origin:
                preflight_headers["Access-Control-Allow-Origin"] = req_origin
            return Response(
                status_code=204,
                content_type="text/plain",
                body=b"",
                headers=preflight_headers,
            )

        matched_path_different_method = False
        allowed_methods: set[str] = set()

        for method, pattern, param_names, handler in self._routes:
            match = pattern.match(normalized_path)
            if match:
                allowed_methods.add(method)
                if method == request.method:
                    path_params = {
                        k: urllib.parse.unquote(v)
                        for k, v in zip(param_names, match.groups(), strict=False)
                    }
                    request.path_params = path_params
                    return handler(request)
                else:
                    matched_path_different_method = True

        if matched_path_different_method:
            methods_str = ", ".join(sorted(allowed_methods))
            return error_response(
                f"Method {request.method} not allowed for {request.path}. Supported: {methods_str}",
                status_code=405,
                code="METHOD_NOT_ALLOWED",
            )

        return None

