"""MCP tools for the Demand domain.

Maps to FastAPI routes under ``/demands`` and ``/DemandAgencyMapping``.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

from ..client import get_client


class OfflineDemandPayload(BaseModel):
    """Payload mirroring ``OfflineDemandCreate`` in the FastAPI app.

    Most fields are optional because the underlying ``POST /demands/manual``
    endpoint accepts a flexible offline-entry shape; supply at least
    ``channel_id``, ``client_id``, ``request_date``, ``designation``,
    ``job_description``, ``location``, ``email_sender`` and ``no_of_resources``.
    """

    channel_id: int = Field(..., description="ID of the demand channel (1=Email, 2=Manual, ...).")
    client_id: int = Field(..., description="ID of the client this demand belongs to.")
    request_id: str | None = Field(default=None, description="External request identifier.")
    request_date: datetime = Field(..., description="Date the request was raised.")
    designation: str = Field(..., description="Job title / designation.")
    job_description: str = Field(..., description="Free-form job description.")
    location: str = Field(..., description="Primary location.")
    email_sender: str = Field(..., description="Sender email (use 'manual' for offline).")
    skills: str | None = Field(default=None, description="Comma-separated skills.")
    experience: str | None = Field(default=None, description="Experience range as text.")
    no_of_resources: int = Field(..., ge=1, description="Number of open positions.")
    priority: str | None = Field(default=None, description="P0/P1/P2/...")
    status_id: int | None = Field(default=None, description="Initial status id.")
    start_date: date | None = None
    end_date: date | None = None
    operation_poc: int | None = Field(default=None, description="User id of the ops POC.")
    duration: str | None = None
    business: str | None = None
    category_id: int | None = None
    min_exp: str | None = Field(default="0", description="Min experience (years).")
    max_exp: str | None = Field(default=None, description="Max experience (years).")
    display_demand_id: str | None = None


def register(mcp: FastMCP) -> None:
    """Register demand-domain tools."""

    @mcp.tool(
        name="list_demands",
        description=(
            "List pending demands with optional search, status filter and "
            "pagination. Mirrors GET /demands/pending_list. Returns the "
            "FastAPI page object {items, total, page, page_size}."
        ),
    )
    async def list_demands(
        q: Annotated[
            str | None,
            Field(description="Search across job_title / location / skill / channel."),
        ] = None,
        status: Annotated[int | None, Field(description="Filter by demand status id.")] = None,
        page: Annotated[int, Field(ge=1, description="Page number (1-based).")] = 1,
        page_size: Annotated[int, Field(ge=1, le=200, description="Items per page.")] = 20,
        sort_by: Annotated[str, Field(description="Sort column (e.g. created_at).")] = "created_at",
        sort_dir: Annotated[
            str, Field(pattern="^(asc|desc)$", description="Sort direction.")
        ] = "desc",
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
        if status is not None:
            params["status"] = status
        return await client.get("/demands/pending_list", params=params)

    @mcp.tool(
        name="get_demand",
        description=(
            "Fetch a single demand by its UUID. Wraps GET /demands/{demand_id}. "
            "Returns the full DemandRead payload."
        ),
    )
    async def get_demand(
        demand_id: Annotated[str, Field(description="Demand UUID.")],
    ) -> Any:
        client = await get_client()
        return await client.get(f"/demands/{demand_id}")

    @mcp.tool(
        name="search_demand_by_request_id",
        description=(
            "Search for a demand by external request_id or display_demand_id. "
            "Wraps GET /demands/by_demand_request_id."
        ),
    )
    async def search_demand_by_request_id(
        search: Annotated[
            str,
            Field(description="External request_id or display_demand_id to look up."),
        ],
    ) -> Any:
        client = await get_client()
        return await client.get("/demands/by_demand_request_id", params={"search": search})

    @mcp.tool(
        name="create_demand",
        description=(
            "Create a manual / offline demand. Wraps POST /demands/manual. "
            "Use this to register a demand that was received outside the "
            "automated email channel."
        ),
    )
    async def create_demand(payload: OfflineDemandPayload) -> Any:
        client = await get_client()
        body = payload.model_dump(mode="json", exclude_none=True)
        return await client.post("/demands/manual", json_body=body)

    @mcp.tool(
        name="update_demand_status",
        description=("Update the status of a demand. Wraps PATCH /demands/update_demand_status."),
    )
    async def update_demand_status(
        demand_id: Annotated[str, Field(description="Demand UUID.")],
        status_id: Annotated[int, Field(description="Numeric status id to set.")],
    ) -> Any:
        client = await get_client()
        return await client.patch(
            "/demands/update_demand_status",
            params={"demand_id": demand_id, "status_id": status_id},
        )

    @mcp.tool(
        name="map_demand_to_agency",
        description=(
            "Assign a list of agencies to a demand. Wraps "
            "POST /DemandAgencyMapping/add_demand_agency_mapping."
        ),
    )
    async def map_demand_to_agency(
        demand_id: Annotated[int, Field(description="Numeric demand id.")],
        agency_ids: Annotated[list[int], Field(description="Agency ids to assign to the demand.")],
    ) -> Any:
        client = await get_client()
        return await client.post(
            "/DemandAgencyMapping/add_demand_agency_mapping",
            json_body={"demand_id": demand_id, "agency_list": agency_ids},
        )
