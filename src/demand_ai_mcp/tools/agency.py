"""MCP tools for agencies and agency-demands.

Maps to FastAPI routes under ``/agencies``, ``/agency-demand`` and
``/agency-demand-candidate-mapping``.
"""

from __future__ import annotations

from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from ..client import get_client


def register(mcp: FastMCP) -> None:
    """Register agency-domain tools."""

    @mcp.tool(
        name="list_agencies",
        description=(
            "List agencies with optional name search and active filter. Wraps "
            "GET /agencies/listing. Returns a paginated page object."
        ),
    )
    async def list_agencies(
        q: Annotated[str | None, Field(description="Search by agency name.")] = None,
        active_only: Annotated[
            bool, Field(description="If True, only return active agencies.")
        ] = True,
        page: Annotated[int, Field(ge=1)] = 1,
        page_size: Annotated[int, Field(ge=1, le=200)] = 20,
        sort_by: Annotated[str, Field()] = "name",
        sort_dir: Annotated[str, Field(pattern="^(asc|desc)$")] = "asc",
    ) -> Any:
        client = await get_client()
        params: dict[str, Any] = {
            "page": page,
            "page_size": page_size,
            "sort_by": sort_by,
            "sort_dir": sort_dir,
        }
        if q is not None:
            params["q"] = q
        if active_only:
            params["is_active"] = True
        return await client.get("/agencies/listing", params=params)

    @mcp.tool(
        name="list_all_agencies",
        description="Return every agency without filters. Wraps GET /agencies/.",
    )
    async def list_all_agencies() -> Any:
        client = await get_client()
        return await client.get("/agencies/")

    @mcp.tool(
        name="agency_client_demands",
        description=(
            "List demands assigned to the currently-authenticated agency POC "
            "user. Wraps GET /agencies/agency/client-demands."
        ),
    )
    async def agency_client_demands(
        page: Annotated[int, Field(ge=1)] = 1,
        page_size: Annotated[int, Field(ge=1, le=200)] = 20,
        sort_by: Annotated[str, Field()] = "start_date",
        sort_dir: Annotated[str, Field(pattern="^(asc|desc)$")] = "desc",
    ) -> Any:
        client = await get_client()
        return await client.get(
            "/agencies/agency/client-demands",
            params={
                "page": page,
                "page_size": page_size,
                "sort_by": sort_by,
                "sort_dir": sort_dir,
            },
        )

    @mcp.tool(
        name="get_demand_positions",
        description=(
            "Get positions and candidate counts for a given demand. Wraps "
            "GET /agencies/demands/{demand_id}/positions."
        ),
    )
    async def get_demand_positions(
        demand_id: Annotated[int, Field(description="Numeric demand id.")],
    ) -> Any:
        client = await get_client()
        return await client.get(f"/agencies/demands/{demand_id}/positions")

    @mcp.tool(
        name="list_agency_demands",
        description=("List agency-demands with pagination. Wraps GET /agency-demand/list."),
    )
    async def list_agency_demands(
        page: Annotated[int, Field(ge=1)] = 1,
        page_size: Annotated[int, Field(ge=1, le=200)] = 20,
        sort_by: Annotated[str, Field()] = "created_date",
        sort_dir: Annotated[str, Field(pattern="^(asc|desc)$")] = "desc",
    ) -> Any:
        client = await get_client()
        return await client.get(
            "/agency-demand/list",
            params={
                "page": page,
                "page_size": page_size,
                "sort_by": sort_by,
                "sort_dir": sort_dir,
            },
        )

    @mcp.tool(
        name="get_agency_demand",
        description="Fetch a single agency-demand by id. Wraps GET /agency-demand/{id}.",
    )
    async def get_agency_demand(
        agency_demand_id: Annotated[int, Field(description="Agency-demand id.")],
    ) -> Any:
        client = await get_client()
        return await client.get(f"/agency-demand/{agency_demand_id}")

    @mcp.tool(
        name="assign_candidate_to_agency_demand",
        description=(
            "Map a candidate to an agency-demand. Wraps POST /agency-demand-candidate-mapping/."
        ),
    )
    async def assign_candidate_to_agency_demand(
        agency_demand_id: Annotated[int, Field(description="Agency-demand id.")],
        candidate_id: Annotated[int, Field(description="Candidate id to assign.")],
    ) -> Any:
        client = await get_client()
        return await client.post(
            "/agency-demand-candidate-mapping/",
            json_body={
                "agency_demand_id": agency_demand_id,
                "candidate_id": candidate_id,
            },
        )

    @mcp.tool(
        name="list_agency_candidates_for_demand",
        description=(
            "List candidates mapped to a demand grouped by agency. Wraps "
            "GET /agency-demand-candidate-mapping/agency-candidate?demand_id=..."
        ),
    )
    async def list_agency_candidates_for_demand(
        demand_id: Annotated[int, Field(description="Numeric demand id.")],
    ) -> Any:
        client = await get_client()
        return await client.get(
            "/agency-demand-candidate-mapping/agency-candidate",
            params={"demand_id": demand_id},
        )
