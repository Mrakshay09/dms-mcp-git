"""MCP tools for the Users / Roles domain (read-only)."""

from __future__ import annotations

from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from ..client import get_client


def register(mcp: FastMCP) -> None:
    """Register user-domain tools."""

    @mcp.tool(
        name="list_users",
        description=(
            "List platform users with search and filters. Wraps GET /users/. "
            "Filters: q (name/email/role), role id, status."
        ),
    )
    async def list_users(
        q: Annotated[str | None, Field(description="Search by name/email/role.")] = None,
        role: Annotated[int | None, Field(description="Role id filter.")] = None,
        status: Annotated[bool | None, Field(description="Active status filter.")] = None,
        page: Annotated[int, Field(ge=1)] = 1,
        page_size: Annotated[int, Field(ge=1, le=200)] = 20,
        sort_by: Annotated[str, Field()] = "created_at",
        sort_dir: Annotated[str, Field(pattern="^(asc|desc)$")] = "desc",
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
        if role is not None:
            params["role"] = role
        if status is not None:
            params["status"] = status
        return await client.get("/users/", params=params)

    @mcp.tool(
        name="get_user",
        description="Fetch a single user by id. Wraps GET /users/{user_id}.",
    )
    async def get_user(
        user_id: Annotated[int, Field(description="User id.")],
    ) -> Any:
        client = await get_client()
        return await client.get(f"/users/{user_id}")
