"""Tests for the MCP resource handlers."""

from __future__ import annotations

import json

import httpx
import pytest
import respx
from mcp.server.fastmcp import FastMCP

from demand_ai_mcp.client import DemandAIClient
from demand_ai_mcp.resources import register_resources

pytestmark = pytest.mark.asyncio


def _mock_login(mock_api: respx.MockRouter) -> None:
    mock_api.post("/auth/login").mock(
        return_value=httpx.Response(200, json={"access_token": "tok", "token_type": "bearer"})
    )


async def _read_resource(mcp: FastMCP, uri: str) -> str:
    contents = await mcp.read_resource(uri)
    contents_list = list(contents)
    assert contents_list, f"resource {uri} returned nothing"
    body = contents_list[0].content
    assert isinstance(body, str)
    return body


async def test_demand_resource_returns_full_payload(
    api_client: DemandAIClient, mock_api: respx.MockRouter
) -> None:
    _mock_login(mock_api)
    mock_api.get("/demands/abc-123").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "message": "ok",
                "data": {"demand_id": "abc-123", "designation": "Data Engineer"},
            },
        )
    )

    mcp = FastMCP(name="test-demand-ai-resources")
    register_resources(mcp)
    body = await _read_resource(mcp, "demand://abc-123")
    payload = json.loads(body)
    assert payload["data"]["designation"] == "Data Engineer"


async def test_dashboard_summary_resource_is_cached(
    api_client: DemandAIClient, mock_api: respx.MockRouter
) -> None:
    _mock_login(mock_api)
    route = mock_api.get("/dashboard/").mock(
        return_value=httpx.Response(200, json={"data": {"open": 1}, "message": "ok"})
    )

    mcp = FastMCP(name="test-demand-ai-resources")
    register_resources(mcp)
    body_a = await _read_resource(mcp, "dashboard://summary")
    body_b = await _read_resource(mcp, "dashboard://summary")

    assert body_a == body_b
    # Cached: backend should have been hit only once.
    assert route.call_count == 1
