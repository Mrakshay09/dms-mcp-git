"""End-to-end smoke tests for each tool module.

We don't go through FastMCP's tool-dispatch machinery; instead we register the
tools with a real FastMCP instance, find the underlying async callable via the
tool manager and invoke it with mocked HTTP responses.

This gives us a fast, deterministic check that:

* the tool is registered with the expected name
* it issues the correct HTTP request to the FastAPI backend
* it returns the decoded payload unchanged
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

import httpx
import pytest
import respx
from mcp.server.fastmcp import FastMCP

from demand_ai_mcp.client import DemandAIClient
from demand_ai_mcp.tools import (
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
from demand_ai_mcp.tools import (
    client as client_tools,
)

pytestmark = pytest.mark.asyncio


def _make_server() -> FastMCP:
    mcp = FastMCP(name="test-demand-ai")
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
    return mcp


def _tool_fn(mcp: FastMCP, name: str) -> Any:
    """Resolve the underlying async function for a tool name."""
    tool = mcp._tool_manager.get_tool(name)
    assert tool is not None, f"tool {name!r} not registered"
    return tool.fn


def _mock_login(mock_api: respx.MockRouter) -> None:
    mock_api.post("/auth/login").mock(
        return_value=httpx.Response(200, json={"access_token": "tok", "token_type": "bearer"})
    )


async def test_list_demands_calls_pending_list(
    api_client: DemandAIClient, mock_api: respx.MockRouter
) -> None:
    _mock_login(mock_api)
    expected = {"success": True, "message": "ok", "data": {"items": [], "total": 0}}
    route = mock_api.get("/demands/pending_list").mock(
        return_value=httpx.Response(200, json=expected)
    )

    mcp = _make_server()
    fn = _tool_fn(mcp, "list_demands")
    result = await fn(q="data engineer", status=1, page=2, page_size=10)

    assert route.called
    request = route.calls.last.request
    qs = dict(request.url.params.multi_items())
    assert qs["q"] == "data engineer"
    assert qs["status"] == "1"
    assert qs["page"] == "2"
    assert qs["page_size"] == "10"
    assert result == expected


async def test_create_demand_serializes_payload(
    api_client: DemandAIClient, mock_api: respx.MockRouter
) -> None:
    _mock_login(mock_api)
    route = mock_api.post("/demands/manual").mock(
        return_value=httpx.Response(200, json={"success": True, "data": None, "message": "ok"})
    )

    mcp = _make_server()
    fn = _tool_fn(mcp, "create_demand")
    payload = demand.OfflineDemandPayload(
        channel_id=2,
        client_id=10,
        request_date=datetime(2026, 1, 15, 9, 0, 0),
        designation="Senior Data Engineer",
        job_description="Build ETL pipelines.",
        location="Bengaluru",
        email_sender="manual",
        no_of_resources=2,
        start_date=date(2026, 2, 1),
    )
    await fn(payload=payload)

    body = route.calls.last.request.read()
    assert b"Senior Data Engineer" in body
    assert b"manual" in body


async def test_list_agencies_active_only(
    api_client: DemandAIClient, mock_api: respx.MockRouter
) -> None:
    _mock_login(mock_api)
    route = mock_api.get("/agencies/listing").mock(
        return_value=httpx.Response(200, json={"items": [], "total": 0})
    )

    mcp = _make_server()
    fn = _tool_fn(mcp, "list_agencies")
    await fn(active_only=True, page=1, page_size=5)

    qs = dict(route.calls.last.request.url.params.multi_items())
    assert qs["is_active"].lower() == "true"
    assert qs["page_size"] == "5"


async def test_search_candidates_combines_query_and_location(
    api_client: DemandAIClient, mock_api: respx.MockRouter
) -> None:
    _mock_login(mock_api)
    route = mock_api.get("/candidates/list").mock(
        return_value=httpx.Response(200, json={"items": [], "total": 0})
    )

    mcp = _make_server()
    fn = _tool_fn(mcp, "search_candidates")
    await fn(skills=["python", "fastapi"], location="Pune", experience_min=3.0)

    qs = dict(route.calls.last.request.url.params.multi_items())
    assert qs["q"] == "Pune"
    assert qs["skill"] == "python"
    assert qs["min_exp"] == "3.0"


async def test_shortlist_candidate_posts_expected_body(
    api_client: DemandAIClient, mock_api: respx.MockRouter
) -> None:
    _mock_login(mock_api)
    route = mock_api.post("/shortlisting/").mock(
        return_value=httpx.Response(200, json={"success": True, "message": "ok", "data": None})
    )

    mcp = _make_server()
    fn = _tool_fn(mcp, "shortlist_candidate")
    await fn(
        demand_id=42,
        resource_id=7,
        position_id=3,
        status_id=1,
        resource_type=shortlisting.ResourceType.EXTERNAL,
    )

    body = route.calls.last.request.read()
    assert b'"resource_id":7' in body or b'"resource_id": 7' in body


async def test_dashboard_summary(api_client: DemandAIClient, mock_api: respx.MockRouter) -> None:
    _mock_login(mock_api)
    route = mock_api.get("/dashboard/").mock(
        return_value=httpx.Response(200, json={"data": {"open": 5}})
    )

    mcp = _make_server()
    fn = _tool_fn(mcp, "dashboard_summary")
    result = await fn(date_from=date(2026, 1, 1), date_to=date(2026, 1, 31))
    assert route.called
    qs = dict(route.calls.last.request.url.params.multi_items())
    assert qs["start_date"] == "2026-01-01"
    assert qs["end_date"] == "2026-01-31"
    assert result == {"data": {"open": 5}}


async def test_recommend_bench_truncates_to_top_k(
    api_client: DemandAIClient, mock_api: respx.MockRouter
) -> None:
    _mock_login(mock_api)
    mock_api.get("/batch-recommendation/employee-skill-match-recommendations").mock(
        return_value=httpx.Response(
            200,
            json={"data": [{"id": i} for i in range(10)], "message": "ok"},
        )
    )

    mcp = _make_server()
    fn = _tool_fn(mcp, "recommend_bench_for_demand")
    result = await fn(demand_id=99, top_k=3)

    assert result["top_k"] == 3
    assert len(result["recommendations"]) == 3


async def test_list_employees_passes_filters(
    api_client: DemandAIClient, mock_api: respx.MockRouter
) -> None:
    _mock_login(mock_api)
    route = mock_api.get("/employees/").mock(
        return_value=httpx.Response(200, json={"items": [], "total": 0})
    )

    mcp = _make_server()
    fn = _tool_fn(mcp, "list_employees")
    await fn(function_id=1, min_exp=2.0, max_exp=8.0)

    qs = dict(route.calls.last.request.url.params.multi_items())
    assert qs["function_id"] == "1"
    assert qs["min_exp"] == "2.0"
    assert qs["max_exp"] == "8.0"


async def test_list_users(api_client: DemandAIClient, mock_api: respx.MockRouter) -> None:
    _mock_login(mock_api)
    route = mock_api.get("/users/").mock(
        return_value=httpx.Response(200, json={"items": [], "total": 0})
    )

    mcp = _make_server()
    fn = _tool_fn(mcp, "list_users")
    await fn(q="alice")
    assert route.called
    qs = dict(route.calls.last.request.url.params.multi_items())
    assert qs["q"] == "alice"


async def test_list_clients(api_client: DemandAIClient, mock_api: respx.MockRouter) -> None:
    _mock_login(mock_api)
    route = mock_api.get("/clients/").mock(
        return_value=httpx.Response(200, json={"success": True, "message": "ok", "data": []})
    )

    mcp = _make_server()
    fn = _tool_fn(mcp, "list_clients")
    result = await fn()
    assert route.called
    assert result == {"success": True, "message": "ok", "data": []}


async def test_list_functions(api_client: DemandAIClient, mock_api: respx.MockRouter) -> None:
    _mock_login(mock_api)
    route = mock_api.get("/functions/all").mock(
        return_value=httpx.Response(200, json={"data": [{"function_id": 1}], "message": "ok"})
    )

    mcp = _make_server()
    fn = _tool_fn(mcp, "list_functions")
    await fn()
    assert route.called


async def test_search_resources_by_skills_posts_expected_payload(
    api_client: DemandAIClient, mock_api: respx.MockRouter
) -> None:
    _mock_login(mock_api)
    route = mock_api.post("/skills/resource-search").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "message": "ok",
                "data": {"items": [], "total": 0},
            },
        )
    )

    mcp = _make_server()
    fn = _tool_fn(mcp, "search_resources_by_skills")
    await fn(
        resource_type="both",
        match_mode="all",
        skill_names=["Python", "FastAPI"],
        min_exp=3.0,
        location="Pune",
    )

    body = route.calls.last.request.read()
    assert (
        b'"skill_names":["Python","FastAPI"]' in body
        or b'"skill_names": ["Python", "FastAPI"]' in body
    )
    assert b'"match_mode":"all"' in body or b'"match_mode": "all"' in body
