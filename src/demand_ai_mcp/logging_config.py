"""Structured logging configuration using ``structlog``.

Two output formats are supported:

* ``json``  - machine-friendly, single-line JSON. Recommended for the stdio
  transport (which uses stderr for logs) and for production deployments.
* ``console`` - colourized human-readable lines for local development.

Call :func:`configure_logging` once at process start-up (the MCP server does
this in :func:`demand_ai_mcp.server.main`).
"""

from __future__ import annotations

import logging
import sys
from typing import Any

import structlog
from structlog.typing import EventDict, Processor


def _drop_color_message_key(_logger: Any, _method_name: str, event_dict: EventDict) -> EventDict:
    """Uvicorn embeds a ``color_message`` key for terminal coloring that we
    don't want in JSON output."""
    event_dict.pop("color_message", None)
    return event_dict


def configure_logging(level: str = "INFO", fmt: str = "json") -> None:
    """Configure stdlib logging + structlog.

    Args:
        level: Logging level name (``DEBUG``/``INFO``/...).
        fmt: ``json`` or ``console``.
    """
    log_level = getattr(logging, level.upper(), logging.INFO)

    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        _drop_color_message_key,
    ]

    if fmt == "json":
        renderer: Processor = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer(colors=True)

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.processors.format_exc_info,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
        cache_logger_on_first_use=True,
    )

    # Bridge stdlib logging -> structlog so libraries (httpx, uvicorn, ...) are
    # rendered consistently.
    handler = logging.StreamHandler(stream=sys.stderr)
    handler.setFormatter(
        structlog.stdlib.ProcessorFormatter(
            foreign_pre_chain=shared_processors,
            processors=[
                structlog.stdlib.ProcessorFormatter.remove_processors_meta,
                renderer,
            ],
        )
    )
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(log_level)
    # Silence overly chatty libraries unless the user explicitly asked for DEBUG.
    if log_level > logging.DEBUG:
        logging.getLogger("httpx").setLevel(logging.WARNING)
        logging.getLogger("httpcore").setLevel(logging.WARNING)


def get_logger(name: str | None = None) -> Any:
    """Return a bound structlog logger.

    The return type is ``Any`` because structlog's bound logger type is
    dynamic at the type level (it composes processors at runtime).
    """
    return structlog.get_logger(name)
