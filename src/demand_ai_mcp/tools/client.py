"""MCP tools for clients and client-agency mapping."""

from __future__ import annotations

from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from ..client import get_client


def register(mcp: FastMCP) -> None:
    """Register client-domain tools."""

    @mcp.tool(
        name="list_clients",
        description=("List all clients (no filtering / pagination). Wraps GET /clients/."),
    )
    async def list_clients() -> Any:
        client = await get_client()
        return await client.get("/clients/")

    @mcp.tool(
        name="list_clients_paginated",
        description=(
            "List clients with search and pagination. Wraps "
            "GET /clients/listing. Returns a page object."
        ),
    )
    async def list_clients_paginated(
        q: Annotated[str | None, Field(description="Search by client name.")] = None,
        active_only: Annotated[
            bool, Field(description="Only return active clients when True.")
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
        return await client.get("/clients/listing", params=params)

    @mcp.tool(
        name="get_agencies_for_client",
        description=(
            "Return the agencies mapped to a given client. Wraps "
            "GET /client-agency-mapping/{client_id}."
        ),
    )
    async def get_agencies_for_client(
        client_id: Annotated[int, Field(description="Client id.")],
    ) -> Any:
        client = await get_client()
        return await client.get(f"/client-agency-mapping/{client_id}")
