"""MCP tools for the Shortlisting domain."""

from __future__ import annotations

from enum import IntEnum
from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from ..client import get_client


class ResourceType(IntEnum):
    """Mirror of ``ResourceTypeEnum`` from the FastAPI app."""

    INTERNAL = 0
    EXTERNAL = 1


def register(mcp: FastMCP) -> None:
    """Register shortlisting-domain tools."""

    @mcp.tool(
        name="shortlist_candidate",
        description=(
            "Create a shortlisting record. Wraps POST /shortlisting/. "
            "``resource_type=1`` for an external candidate (Candidate.id), "
            "``resource_type=0`` for an internal employee (Employee.id). "
            "``status_id`` is the desired initial shortlisting status."
        ),
    )
    async def shortlist_candidate(
        demand_id: Annotated[int, Field(description="Numeric demand id.")],
        resource_id: Annotated[
            int,
            Field(description="Candidate id (external) or employee id (internal)."),
        ],
        position_id: Annotated[
            int,
            Field(description="Demand position id this shortlisting is for."),
        ],
        status_id: Annotated[
            int,
            Field(description="Initial shortlisting status id."),
        ],
        resource_type: Annotated[
            ResourceType,
            Field(description="0=INTERNAL employee, 1=EXTERNAL candidate."),
        ] = ResourceType.EXTERNAL,
        notes: Annotated[
            str | None,
            Field(
                description=(
                    "Optional free-form notes. The backend does not currently "
                    "persist notes; provided here for forward-compatibility."
                ),
            ),
        ] = None,
    ) -> Any:
        client = await get_client()
        body = {
            "resource_type": int(resource_type),
            "resource_id": resource_id,
            "status_id": status_id,
            "demand_id": demand_id,
            "position_id": position_id,
        }
        result = await client.post("/shortlisting/", json_body=body)
        if notes:
            result = {"result": result, "notes": notes}
        return result

    @mcp.tool(
        name="list_shortlisted",
        description=(
            "List shortlisted resources for a demand (or all when omitted). "
            "Wraps GET /shortlisting/list."
        ),
    )
    async def list_shortlisted(
        demand_id: Annotated[int | None, Field(description="Optional demand id filter.")] = None,
    ) -> Any:
        client = await get_client()
        params = {"demand_id": demand_id} if demand_id is not None else None
        return await client.get("/shortlisting/list", params=params)

    @mcp.tool(
        name="update_shortlisting_status",
        description=(
            "Update the status of a shortlisting record. Wraps "
            "PATCH /shortlisting/{shortlisting_id}/status."
        ),
    )
    async def update_shortlisting_status(
        shortlisting_id: Annotated[int, Field(description="Shortlisting id.")],
        status_id: Annotated[int, Field(description="New status id.")],
    ) -> Any:
        client = await get_client()
        return await client.patch(
            f"/shortlisting/{shortlisting_id}/status",
            json_body={"status_id": status_id},
        )
