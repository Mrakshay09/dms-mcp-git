"""MCP resources exposed by the Demand AI server.

Resources are read-only addressable views over the backend that LLM clients
can attach to a conversation (vs. tools, which the LLM invokes). We expose:

* ``demand://{demand_id}`` - the full demand JSON.
* ``candidate://{candidate_id}`` - candidate profile and associated demands.
* ``dashboard://summary`` - a snapshot of the top-level KPIs, cached for
  ``DEMAND_AI_CACHE_TTL`` seconds (default 60).
"""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any

from mcp.server.fastmcp import FastMCP

from .client import get_client
from .config import get_settings


class _TTLCache:
    """Tiny async-safe TTL cache for resource snapshots."""

    def __init__(self, ttl_seconds: int) -> None:
        self._ttl = ttl_seconds
        self._lock = asyncio.Lock()
        self._store: dict[str, tuple[float, Any]] = {}

    async def get_or_set(self, key: str, factory: Any) -> Any:
        async with self._lock:
            now = time.monotonic()
            if key in self._store:
                expires_at, value = self._store[key]
                if expires_at > now:
                    return value
            value = await factory()
            self._store[key] = (now + self._ttl, value)
            return value

    async def invalidate(self, key: str | None = None) -> None:
        async with self._lock:
            if key is None:
                self._store.clear()
            else:
                self._store.pop(key, None)


_settings = get_settings()
_resource_cache = _TTLCache(ttl_seconds=_settings.demand_ai_cache_ttl)


def register_resources(mcp: FastMCP) -> None:
    """Register all MCP resources."""

    @mcp.resource(
        "demand://{demand_id}",
        description="Full JSON payload for a single demand (by UUID).",
        mime_type="application/json",
    )
    async def demand_resource(demand_id: str) -> str:
        client = await get_client()
        payload = await client.get(f"/demands/{demand_id}")
        return json.dumps(payload, default=str, indent=2)

    @mcp.resource(
        "candidate://{candidate_id}",
        description=(
            "Candidate profile snapshot. Combines the candidate's associated "
            "demands with the agency-candidate mapping (when available)."
        ),
        mime_type="application/json",
    )
    async def candidate_resource(candidate_id: str) -> str:
        client = await get_client()
        try:
            cid = int(candidate_id)
        except ValueError as exc:
            raise ValueError(f"candidate_id must be an integer, got {candidate_id!r}") from exc
        demands = await client.get(f"/candidates/{cid}/demands")
        return json.dumps(
            {"candidate_id": cid, "associated_demands": demands},
            default=str,
            indent=2,
        )

    @mcp.resource(
        "dashboard://summary",
        description=(
            "Cached snapshot of the top-level dashboard KPIs. Honours the "
            "DEMAND_AI_CACHE_TTL setting (default 60 seconds)."
        ),
        mime_type="application/json",
    )
    async def dashboard_summary_resource() -> str:
        async def factory() -> Any:
            client = await get_client()
            return await client.get("/dashboard/")

        payload = await _resource_cache.get_or_set("dashboard://summary", factory)
        return json.dumps(payload, default=str, indent=2)
