"""Tool registration aggregator.

Each module under :mod:`demand_ai_mcp.tools` exposes a ``register(mcp)``
function that adds its tools to the FastMCP server. The top-level
:func:`register_all_tools` is invoked once from :mod:`demand_ai_mcp.server`.
"""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from . import (
    agency,
    bench_recommendation,
    candidate,
    configuration,
    dashboard,
    demand,
    employee,
    shortlisting,
    users,
)
from . import (
    client as client_tools,
)


def register_all_tools(mcp: FastMCP) -> None:
    """Register every tool module with the given FastMCP server."""
    demand.register(mcp)
    agency.register(mcp)
    client_tools.register(mcp)
    candidate.register(mcp)
    shortlisting.register(mcp)
    dashboard.register(mcp)
    bench_recommendation.register(mcp)
    employee.register(mcp)
    users.register(mcp)
    configuration.register(mcp)


__all__ = ["register_all_tools"]
