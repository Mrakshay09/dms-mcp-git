"""Helpers for normalising responses from the Demand AI FastAPI app.

Most FastAPI endpoints wrap their payloads in a ``{success, message, data}``
envelope (see ``zs-demand-ai/src/app/util/response_util.py``).  The MCP layer
exposes results in a more LLM-friendly shape — :func:`unwrap` extracts ``data``
when present while still returning the full response for non-conforming
endpoints (e.g. dashboards, bench recommendations).
"""

from __future__ import annotations

from typing import Any


def unwrap(payload: Any) -> Any:
    """Return ``payload["data"]`` when payload looks like the FastAPI envelope.

    A response is considered "wrapped" when it is a ``dict`` containing a
    boolean ``success`` field and a ``data`` field. Otherwise the payload is
    returned unchanged.
    """
    if (
        isinstance(payload, dict)
        and "success" in payload
        and isinstance(payload.get("success"), bool)
        and "data" in payload
    ):
        return payload["data"]
    return payload


def envelope(payload: Any) -> dict[str, Any]:
    """Wrap an arbitrary payload in a stable MCP-friendly envelope.

    Useful for tools that want to attach a human-readable message alongside
    the data without leaking the raw FastAPI envelope.
    """
    return {"data": payload}
