"""MCP tools for the Dashboard domain."""

from __future__ import annotations

from datetime import date
from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from ..client import get_client


def _build_filters(
    *,
    start_date: date | None,
    end_date: date | None,
    channel_id: int | None,
    position_status_id: int | None,
    category_id: int | None,
    priority: str | None,
    function_id: int | None,
    sub_function_id: int | None,
    candidate_status_id: int | None,
) -> dict[str, Any]:
    """Build a query-parameter dict matching ``RequiredDashboardFilters``."""
    params: dict[str, Any] = {}
    if start_date is not None:
        params["start_date"] = start_date.isoformat()
    if end_date is not None:
        params["end_date"] = end_date.isoformat()
    if channel_id is not None:
        params["channel_id"] = channel_id
    if position_status_id is not None:
        params["position_status_id"] = position_status_id
    if category_id is not None:
        params["category_id"] = category_id
    if priority is not None:
        params["priority"] = priority
    if function_id is not None:
        params["function_id"] = function_id
    if sub_function_id is not None:
        params["sub_function_id"] = sub_function_id
    if candidate_status_id is not None:
        params["candidate_status_id"] = candidate_status_id
    return params


def register(mcp: FastMCP) -> None:
    """Register dashboard-domain tools."""

    @mcp.tool(
        name="dashboard_summary",
        description=(
            "Return top-level KPIs for the demand dashboard. Wraps "
            "GET /dashboard/. Accepts the standard date/channel/category filters."
        ),
    )
    async def dashboard_summary(
        date_from: Annotated[date | None, Field(description="Inclusive start date.")] = None,
        date_to: Annotated[date | None, Field(description="Inclusive end date.")] = None,
        channel_id: Annotated[int | None, Field()] = None,
        category_id: Annotated[int | None, Field()] = None,
        priority: Annotated[str | None, Field()] = None,
        function_id: Annotated[int | None, Field()] = None,
        sub_function_id: Annotated[int | None, Field()] = None,
    ) -> Any:
        client = await get_client()
        params = _build_filters(
            start_date=date_from,
            end_date=date_to,
            channel_id=channel_id,
            position_status_id=None,
            category_id=category_id,
            priority=priority,
            function_id=function_id,
            sub_function_id=sub_function_id,
            candidate_status_id=None,
        )
        return await client.get("/dashboard/", params=params)

    @mcp.tool(
        name="dashboard_demand_aging",
        description=(
            "Return demand-aging buckets. Wraps GET /dashboard/demand_aging. "
            "Optionally filter by priority (P0/P1/...)."
        ),
    )
    async def dashboard_demand_aging(
        date_from: Annotated[date | None, Field()] = None,
        date_to: Annotated[date | None, Field()] = None,
        priority: Annotated[str | None, Field()] = None,
        channel_id: Annotated[int | None, Field()] = None,
        category_id: Annotated[int | None, Field()] = None,
        function_id: Annotated[int | None, Field()] = None,
        sub_function_id: Annotated[int | None, Field()] = None,
    ) -> Any:
        client = await get_client()
        params = _build_filters(
            start_date=date_from,
            end_date=date_to,
            channel_id=channel_id,
            position_status_id=None,
            category_id=category_id,
            priority=priority,
            function_id=function_id,
            sub_function_id=sub_function_id,
            candidate_status_id=None,
        )
        if priority is not None:
            params["priority"] = priority
        return await client.get("/dashboard/demand_aging", params=params)

    @mcp.tool(
        name="dashboard_active_demands",
        description=(
            "List active demands with global search, pagination and sorting. "
            "Wraps GET /dashboard/active_demands."
        ),
    )
    async def dashboard_active_demands(
        q: Annotated[str | None, Field(description="Global search across all columns.")] = None,
        date_from: Annotated[date | None, Field()] = None,
        date_to: Annotated[date | None, Field()] = None,
        channel_id: Annotated[int | None, Field()] = None,
        category_id: Annotated[int | None, Field()] = None,
        priority: Annotated[str | None, Field()] = None,
        page: Annotated[int, Field(ge=1)] = 1,
        page_size: Annotated[int, Field(ge=1, le=200)] = 20,
        sort_by: Annotated[str, Field()] = "created_date",
        sort_dir: Annotated[str, Field(pattern="^(asc|desc)$")] = "desc",
    ) -> Any:
        client = await get_client()
        params = _build_filters(
            start_date=date_from,
            end_date=date_to,
            channel_id=channel_id,
            position_status_id=None,
            category_id=category_id,
            priority=priority,
            function_id=None,
            sub_function_id=None,
            candidate_status_id=None,
        )
        params.update(
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_dir=sort_dir,
        )
        if q is not None:
            params["q"] = q
        return await client.get("/dashboard/active_demands", params=params)

    @mcp.tool(
        name="dashboard_demand_funnel",
        description=(
            "Convenience wrapper that combines the dashboard summary with "
            "active demands to give a funnel-shaped view (open / shortlisted / "
            "offered / onboarded). Internally calls /dashboard/ and "
            "/dashboard/active_demands."
        ),
    )
    async def dashboard_demand_funnel(
        date_from: Annotated[date | None, Field()] = None,
        date_to: Annotated[date | None, Field()] = None,
    ) -> Any:
        client = await get_client()
        params = _build_filters(
            start_date=date_from,
            end_date=date_to,
            channel_id=None,
            position_status_id=None,
            category_id=None,
            priority=None,
            function_id=None,
            sub_function_id=None,
            candidate_status_id=None,
        )
        summary = await client.get("/dashboard/", params=params)
        active = await client.get(
            "/dashboard/active_demands",
            params={**params, "page": 1, "page_size": 50},
        )
        return {"summary": summary, "active_demands": active}

    @mcp.tool(
        name="dashboard_top_ten_pmo_rejects",
        description=(
            "Return the top-ten categories with PMO rejects. Wraps GET /dashboard/top_ten."
        ),
    )
    async def dashboard_top_ten_pmo_rejects(
        date_from: Annotated[date | None, Field()] = None,
        date_to: Annotated[date | None, Field()] = None,
    ) -> Any:
        client = await get_client()
        params = _build_filters(
            start_date=date_from,
            end_date=date_to,
            channel_id=None,
            position_status_id=None,
            category_id=None,
            priority=None,
            function_id=None,
            sub_function_id=None,
            candidate_status_id=None,
        )
        return await client.get("/dashboard/top_ten", params=params)

    @mcp.tool(
        name="dashboard_candidate_performance",
        description=(
            "Return candidate-performance tracking metrics. Wraps "
            "GET /dashboard/candidate_performance."
        ),
    )
    async def dashboard_candidate_performance(
        date_from: Annotated[date | None, Field()] = None,
        date_to: Annotated[date | None, Field()] = None,
    ) -> Any:
        client = await get_client()
        params = _build_filters(
            start_date=date_from,
            end_date=date_to,
            channel_id=None,
            position_status_id=None,
            category_id=None,
            priority=None,
            function_id=None,
            sub_function_id=None,
            candidate_status_id=None,
        )
        return await client.get("/dashboard/candidate_performance", params=params)
