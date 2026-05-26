"""MCP tools for the Employee domain (read-only by default)."""

from __future__ import annotations

from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from ..client import get_client


def register(mcp: FastMCP) -> None:
    """Register employee-domain tools."""

    @mcp.tool(
        name="list_employees",
        description=(
            "List employees with rich filtering: text search, status, "
            "function/sub-function/category, experience range, pagination. "
            "Wraps GET /employees/."
        ),
    )
    async def list_employees(
        q: Annotated[
            str | None,
            Field(description="Search across name / ns_id / location / work_location."),
        ] = None,
        status: Annotated[int | None, Field(description="Employee status id filter.")] = None,
        function_id: Annotated[int | None, Field()] = None,
        sub_function_id: Annotated[int | None, Field()] = None,
        category_id: Annotated[int | None, Field()] = None,
        min_exp: Annotated[
            float | None, Field(ge=0, description="Minimum years of experience.")
        ] = None,
        max_exp: Annotated[
            float | None, Field(ge=0, description="Maximum years of experience.")
        ] = None,
        page: Annotated[int, Field(ge=1)] = 1,
        page_size: Annotated[int, Field(ge=1, le=200)] = 20,
        sort_by: Annotated[str, Field()] = "ns_id",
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
        if status is not None:
            params["status"] = status
        if function_id is not None:
            params["function_id"] = function_id
        if sub_function_id is not None:
            params["sub_function_id"] = sub_function_id
        if category_id is not None:
            params["category_id"] = category_id
        if min_exp is not None:
            params["min_exp"] = min_exp
        if max_exp is not None:
            params["max_exp"] = max_exp
        return await client.get("/employees/", params=params)
