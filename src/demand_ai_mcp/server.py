"""FastMCP server bootstrap and CLI entry point.

Run modes
---------

stdio (default, used by Cursor / Claude Desktop)::

    demand-ai-mcp
    demand-ai-mcp --transport stdio

Streamable HTTP (for remote clients / health-checked deployments)::

    demand-ai-mcp --transport http --host 0.0.0.0 --port 8765

Discovery via ``mcp dev``::

    mcp dev src/demand_ai_mcp/server.py
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import sys
from collections.abc import Sequence
from typing import Final

from mcp.server.fastmcp import FastMCP

from .client import close_client, get_client
from .config import get_settings
from .logging_config import configure_logging, get_logger
from .prompts import register_prompts
from .resources import register_resources
from .tools import register_all_tools

SERVER_NAME: Final[str] = "demand-ai"
SERVER_INSTRUCTIONS: Final[str] = (
    "MCP server for the ZS Demand AI platform. Use these tools to read, "
    "search, and update demands, agencies, candidates, shortlistings, bench "
    "recommendations, employees, clients, users, and dashboard KPIs. Every "
    "tool call goes through the FastAPI backend at DEMAND_AI_BASE_URL; the "
    "backend must be running and reachable. When a tool returns an error, "
    "inspect the status_code and body — they include the FastAPI error "
    "message you can use to self-correct (e.g. invalid IDs, missing fields, "
    "auth issues)."
)


def build_server() -> FastMCP:
    """Construct and fully configure a FastMCP server instance."""
    settings = get_settings()
    configure_logging(level=settings.log_level, fmt=settings.log_format)
    logger = get_logger(__name__)
    logger.info(
        "server.build",
        base_url=settings.base_url,
        has_credentials=bool(settings.demand_ai_username and settings.demand_ai_password),
    )

    mcp = FastMCP(
        name=SERVER_NAME,
        instructions=SERVER_INSTRUCTIONS,
    )

    register_all_tools(mcp)
    register_resources(mcp)
    register_prompts(mcp)

    return mcp


# A module-level instance lets ``mcp dev src/demand_ai_mcp/server.py`` discover
# the server without invoking ``main``.
mcp: FastMCP = build_server()


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="demand-ai-mcp",
        description="MCP server exposing the ZS Demand AI FastAPI platform.",
    )
    parser.add_argument(
        "--transport",
        choices=["stdio", "http", "streamable-http"],
        default="stdio",
        help="Transport to bind. 'http' is an alias for 'streamable-http'.",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host to bind when --transport=http (default: 127.0.0.1).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8765,
        help="Port to bind when --transport=http (default: 8765).",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Console-script entry point."""
    args = _parse_args(argv)
    logger = get_logger(__name__)

    transport = "streamable-http" if args.transport == "http" else args.transport

    try:
        if transport == "stdio":
            logger.info("server.start", transport="stdio")
            mcp.run(transport="stdio")
        else:
            # FastMCP reads host/port from its settings for the HTTP transports.
            mcp.settings.host = args.host
            mcp.settings.port = args.port
            logger.info(
                "server.start",
                transport=transport,
                host=args.host,
                port=args.port,
            )
            mcp.run(transport="streamable-http")
    except KeyboardInterrupt:
        logger.info("server.shutdown.signal", signal="SIGINT")
    finally:
        # Best-effort: close the singleton client so we don't leak sockets.
        # RuntimeError happens when an event loop was already running.
        with contextlib.suppress(RuntimeError):
            asyncio.run(close_client())

    return 0


async def _eager_login() -> None:
    """Optional: warm up the JWT cache before the first tool call.

    Not invoked automatically — exported so tests / callers can opt in.
    """
    client = await get_client()
    await client.request("GET", "/auth/login", auth_required=False)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
