"""Buttress local HTTP API server and visual architecture platform.

Provides the local desktop-first backend for 'buttress show', exposing RESTful
endpoints for project analysis, dependency graph exploration, contract management,
baseline diffing, and multi-format reports.
"""

from buttress.server.server import ButtressServer, start_server

__all__ = ["ButtressServer", "start_server"]

