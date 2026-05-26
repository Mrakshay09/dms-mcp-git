"""MCP tools for bench / skill-match recommendations."""

from __future__ import annotations

from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from ..client import get_client


def register(mcp: FastMCP) -> None:
    """Register bench-recommendation tools."""

    @mcp.tool(
        name="recommend_bench_for_demand",
        description=(
            "Return ranked bench-employee recommendations for a demand. Wraps "
            "GET /batch-recommendation/employee-skill-match-recommendations. "
            "Set top_k to bound the number of returned candidates."
        ),
    )
    async def recommend_bench_for_demand(
        demand_id: Annotated[int, Field(description="Numeric demand id.")],
        top_k: Annotated[
            int,
            Field(ge=1, le=100, description="Maximum number of recommendations to return."),
        ] = 5,
    ) -> Any:
        client = await get_client()
        payload = await client.get(
            "/batch-recommendation/employee-skill-match-recommendations",
            params={"demand_id": demand_id},
        )
        results = _truncate(payload, top_k)
        return {"demand_id": demand_id, "top_k": top_k, "recommendations": results}

    @mcp.tool(
        name="recommend_candidates_for_demand",
        description=(
            "Return ranked external-candidate recommendations for a demand. "
            "Wraps GET /batch-recommendation/candidate-skill-match-recommendations."
        ),
    )
    async def recommend_candidates_for_demand(
        demand_id: Annotated[int, Field(description="Numeric demand id.")],
        top_k: Annotated[int, Field(ge=1, le=100)] = 10,
    ) -> Any:
        client = await get_client()
        payload = await client.get(
            "/batch-recommendation/candidate-skill-match-recommendations",
            params={"demand_id": demand_id},
        )
        results = _truncate(payload, top_k)
        return {"demand_id": demand_id, "top_k": top_k, "recommendations": results}


def _truncate(payload: Any, top_k: int) -> Any:
    """Slice the recommendation list to ``top_k`` if it's list-shaped."""
    if isinstance(payload, dict) and isinstance(payload.get("data"), list):
        return payload["data"][:top_k]
    if isinstance(payload, list):
        return payload[:top_k]
    return payload
