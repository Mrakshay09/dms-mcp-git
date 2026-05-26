"""ZS Demand AI Model Context Protocol (MCP) server.

This package exposes the ZS Demand AI FastAPI platform (demands, agencies,
candidates, shortlisting, bench recommendation, dashboards, configuration,
etc.) as MCP tools, resources, and prompts so that MCP-compatible clients
(Cursor, Claude Desktop, custom clients) can drive the platform with natural
language.
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__"]
