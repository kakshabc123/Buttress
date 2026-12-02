"""Local multithreaded HTTP server implementation for Buttress visual platform."""

from __future__ import annotations

import ipaddress
import json
import mimetypes
import os
import socket
import threading
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional

from buttress.api.project import Project
from buttress.domain.exceptions import SecurityTraversalError
from buttress.server.api.handlers import register_api_routes
from buttress.server.router import Request, Response, Router, error_response
from buttress.server.security import is_loopback_host, validate_host, validate_origin


class ButtressRequestHandler(BaseHTTPRequestHandler):
    """HTTP request handler routing between static assets and the REST API."""

    server: ButtressThreadingServer

    def do_GET(self) -> None:
        self._handle_request("GET")

    def do_POST(self) -> None:
        self._handle_request("POST")

    def do_PUT(self) -> None:
        self._handle_request("PUT")

    def do_PATCH(self) -> None:
        self._handle_request("PATCH")

    def do_DELETE(self) -> None:
        self._handle_request("DELETE")

    def do_OPTIONS(self) -> None:
        self._handle_request("OPTIONS")

    def _handle_request(self, method: str) -> None:
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        query_params = urllib.parse.parse_qs(parsed_url.query)

        # 1. Host header (DNS rebinding) & Origin (CSRF) validation
        if not validate_host(self.headers.get("Host"), self.server.port):
            self._send_response(error_response("Untrusted Host header rejected.", status_code=403, code="FORBIDDEN"))
            return
        origin = self.headers.get("Origin")
        origin_to_validate = origin
        if origin is None:
            referer = self.headers.get("Referer")
            if referer is not None:
                try:
                    parsed_referer = urllib.parse.urlsplit(referer)
                except ValueError:
                    origin_to_validate = referer
                else:
                    if referer != referer.strip() or any(
                        char.isspace() or ord(char) < 0x20 or ord(char) == 0x7F
                        for char in referer
                    ):
                        origin_to_validate = referer
                    else:
                        origin_to_validate = urllib.parse.urlunsplit(
                            (parsed_referer.scheme, parsed_referer.netloc, "", "", "")
                        )
        if not validate_origin(origin_to_validate, self.server.host, self.server.port):
            self._send_response(error_response("Cross-origin request rejected for security.", status_code=403, code="FORBIDDEN"))
            return

        # 2. Check if API request
        if path.startswith("/api/"):
            try:
                raw_cl = self.headers.get("Content-Length", "0")
                content_length = int(raw_cl)
                if content_length < 0:
                    content_length = 0
            except (ValueError, TypeError):
                self._send_response(error_response("Invalid Content-Length header", status_code=400, code="BAD_REQUEST"))
                return

            # Security: Bound request body size to mitigate Denial of Service (DoS) memory exhaustion
            max_body_size = 10 * 1024 * 1024  # 10 MB payload limit
            if content_length > max_body_size:
                self._send_response(error_response("Request payload exceeds maximum allowed size (10MB)", status_code=413, code="PAYLOAD_TOO_LARGE"))
                return

            body_bytes = self.rfile.read(content_length) if content_length > 0 else b""
            req = Request(
                method=method,
                path=path,
                query_params=query_params,
                headers=dict(self.headers),
                body_bytes=body_bytes,
                path_params={},
                validated_origin=origin,
            )
            try:
                with self.server.api_lock:
                    response = self.server.router.dispatch(req)
                if response is None:
                    response = error_response(f"API endpoint not found: {method} {path}", status_code=404, code="NOT_FOUND")
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                response = error_response(f"Malformed JSON request body: {exc}", status_code=400, code="BAD_REQUEST")
            except Exception as exc:
                response = error_response(f"Internal server error: {exc}", status_code=500, code="INTERNAL_SERVER_ERROR")

            self._send_response(response)
            return

        # 3. Static asset serving
        if method != "GET":
            self._send_response(error_response("Method not allowed", status_code=405, code="METHOD_NOT_ALLOWED"))
            return

        self._serve_static_file(path)

    def _serve_static_file(self, url_path: str) -> None:
        """Serve static files from the bundled static/ directory with strict sandbox boundaries."""
        static_dir = self.server.static_dir
        decoded_path = urllib.parse.unquote(url_path)

        if "\x00" in decoded_path:
            self._send_response(error_response("Invalid path with null bytes", status_code=400, code="BAD_REQUEST"))
            return

        if decoded_path == "/" or not decoded_path:
            rel_path = "index.html"
        else:
            rel_path = decoded_path.lstrip("/")

        target_file = (static_dir / rel_path).resolve()

        # Sandbox check: ensure target_file is inside static_dir
        try:
            target_file.relative_to(static_dir.resolve())
        except ValueError:
            self._send_response(error_response("Forbidden file path: traversal outside static root rejected", status_code=403, code="FORBIDDEN"))
            return

        if not target_file.is_file():
            # Single-page app fallback: serve index.html for frontend client routes
            index_file = static_dir / "index.html"
            if index_file.is_file():
                target_file = index_file
            else:
                self._send_response(error_response(f"File not found: {url_path}", status_code=404, code="NOT_FOUND"))
                return

        content_type, _ = mimetypes.guess_type(str(target_file))
        if not content_type:
            content_type = "application/octet-stream"
        if content_type.startswith("text/") or content_type in ("application/javascript", "application/json"):
            content_type += "; charset=utf-8"

        try:
            content_bytes = target_file.read_bytes()
            resp = Response(
                status_code=200,
                content_type=content_type,
                body=content_bytes,
                headers={"Content-Type": content_type, "Cache-Control": "no-cache"},
            )
            self._send_response(resp)
        except Exception as exc:
            self._send_response(error_response(f"Failed to read file: {exc}", status_code=500))

    def _send_response(self, resp: Response) -> None:
        """Send formatted HTTP response to client."""
        self.send_response(resp.status_code)
        headers = dict(resp.headers)
        headers.setdefault("X-Content-Type-Options", "nosniff")
        headers.setdefault("X-Frame-Options", "DENY")
        headers.setdefault("Referrer-Policy", "no-referrer")
        headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
        )
        for key, val in headers.items():
            self.send_header(key, val)
        self.send_header("Content-Length", str(len(resp.body)))
        try:
            self.end_headers()
            self.wfile.write(resp.body)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass

    def log_message(self, format: str, *args: object) -> None:
        """Quiet default logging in production."""
        if os.getenv("BUTTRESS_SERVER_DEBUG"):
            super().log_message(format, *args)


def _resolve_address_family(host: str) -> socket.AddressFamily:
    """Return AF_INET6 for IPv6 literals and AF_INET otherwise."""
    try:
        ip = ipaddress.ip_address(host.strip())
        return socket.AF_INET6 if ip.version == 6 else socket.AF_INET
    except ValueError:
        return socket.AF_INET


def _format_url_host(host: str) -> str:
    """Bracket IPv6 literal hosts for HTTP URL formatting."""
    cleaned = host.strip()
    try:
        if ipaddress.ip_address(cleaned).version == 6:
            return f"[{cleaned}]"
    except ValueError:
        pass
    return cleaned


class ButtressThreadingServer(ThreadingHTTPServer):
    """Extended ThreadingHTTPServer holding router and project state."""

    allow_reuse_address = True

    def __init__(
        self,
        server_address: tuple[str, int],
        RequestHandlerClass: type[BaseHTTPRequestHandler],
        router: Router,
        project: Project,
        static_dir: Path,
    ) -> None:
        self.address_family = _resolve_address_family(server_address[0])
        super().__init__(server_address, RequestHandlerClass)
        self.host = server_address[0]
        self.port = self.server_address[1]
        self.router = router
        self.project = project
        self.static_dir = static_dir
        self.api_lock = threading.RLock()


class ButtressServer:
    """Manages the lifecycle of the Buttress local HTTP server."""

    def __init__(
        self,
        project: Project,
        host: str = "127.0.0.1",
        port: int = 8765,
        static_dir: Optional[Path] = None,
    ) -> None:
        self.project = project
        self.host = host
        self.requested_port = port
        self.actual_port = port
        self.static_dir = (static_dir or Path(__file__).parent / "static").resolve()
        self.router = Router()
        register_api_routes(self.router, self.project)
        self._server: Optional[ButtressThreadingServer] = None
        self._thread: Optional[threading.Thread] = None

    def start(self, auto_port: bool = True) -> str:
        """Bind and start server, returning the root URL."""
        if not is_loopback_host(self.host):
            raise SecurityTraversalError(
                path=self.host,
                base_dir="loopback",
                reason=f"Security violation: Binding Buttress server to non-loopback interface '{self.host}' is prohibited.",
            )
        port = self.requested_port
        max_port = port + 35 if auto_port and port > 0 else port

        while port <= max_port:
            try:
                self._server = ButtressThreadingServer(
                    (self.host, port),
                    ButtressRequestHandler,
                    self.router,
                    self.project,
                    self.static_dir,
                )
                self.actual_port = self._server.server_address[1]
                self._server.port = self.actual_port
                break
            except OSError as exc:
                if auto_port and port > 0 and port < max_port:
                    port += 1
                else:
                    raise OSError(f"Failed to bind Buttress server to {self.host}:{port}: {exc}") from exc

        url = f"http://{_format_url_host(self.host)}:{self.actual_port}/"
        return url

    def serve_forever(self) -> None:
        """Run server loop (blocking)."""
        if self._server:
            self._serving = True
            try:
                self._server.serve_forever()
            except (KeyboardInterrupt, SystemExit):
                self.stop()
            finally:
                self._serving = False

    def start_background(self) -> str:
        """Start server in daemon background thread."""
        url = self.start(auto_port=True)
        if self._server:
            self._serving = True
            self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
            self._thread.start()
        return url

    def stop(self) -> None:
        """Stop server gracefully."""
        if self._server:
            if getattr(self, "_serving", False) or (self._thread and self._thread.is_alive()):
                self._server.shutdown()
            self._server.server_close()
            self._server = None
            self._serving = False


def start_server(
    project: Project,
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = True,
) -> None:
    """Start Buttress visual server and optionally launch browser."""
    server = ButtressServer(project, host=host, port=port)
    url = server.start(auto_port=True)
    print("\n  [Buttress Visual Platform]")
    print(f"  Project: {project.name}")
    print(f"  Workspace: {project.root}")
    print(f"  Server running at: {url}")
    print("  Press Ctrl+C to stop.\n")

    if open_browser:
        webbrowser.open(url)

    server.serve_forever()

