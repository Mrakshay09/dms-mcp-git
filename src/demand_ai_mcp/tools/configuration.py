"""MCP tools for the Configuration domain (functions, sub-functions, sub-categories, skills)."""

from __future__ import annotations

from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from ..client import get_client


def register(mcp: FastMCP) -> None:
    """Register configuration-domain tools."""

    # ------------------------------------------------------------------ #
    # Functions                                                          #
    # ------------------------------------------------------------------ #

    @mcp.tool(
        name="list_functions",
        description="List functions (no pagination). Wraps GET /functions/all.",
    )
    async def list_functions() -> Any:
        client = await get_client()
        return await client.get("/functions/all")

    @mcp.tool(
        name="get_function",
        description="Fetch a single function by id. Wraps GET /functions/{function_id}.",
    )
    async def get_function(
        function_id: Annotated[int, Field(description="Function id.")],
    ) -> Any:
        client = await get_client()
        return await client.get(f"/functions/{function_id}")

    @mcp.tool(
        name="get_function_hierarchy",
        description=(
            "Return the full function -> sub-function -> sub-category -> "
            "skill hierarchy. Wraps GET /functions/hierarchy."
        ),
    )
    async def get_function_hierarchy() -> Any:
        client = await get_client()
        return await client.get("/functions/hierarchy")

    # ------------------------------------------------------------------ #
    # Sub-functions                                                      #
    # ------------------------------------------------------------------ #

    @mcp.tool(
        name="list_sub_functions",
        description="List sub-functions. Wraps GET /sub-functions/all.",
    )
    async def list_sub_functions() -> Any:
        client = await get_client()
        return await client.get("/sub-functions/all")

    @mcp.tool(
        name="get_sub_functions_for_function",
        description=(
            "Return sub-functions belonging to a function. Wraps "
            "GET /sub-functions/function/{function_id}."
        ),
    )
    async def get_sub_functions_for_function(
        function_id: Annotated[int, Field(description="Function id.")],
    ) -> Any:
        client = await get_client()
        return await client.get(f"/sub-functions/function/{function_id}")

    # ------------------------------------------------------------------ #
    # Sub-categories                                                     #
    # ------------------------------------------------------------------ #

    @mcp.tool(
        name="list_sub_categories",
        description="List sub-categories. Wraps GET /sub-categories/all.",
    )
    async def list_sub_categories() -> Any:
        client = await get_client()
        return await client.get("/sub-categories/all")

    @mcp.tool(
        name="get_sub_category",
        description=(
            "Fetch a single sub-category by id. Wraps GET /sub-categories/{sub_category_id}."
        ),
    )
    async def get_sub_category(
        sub_category_id: Annotated[int, Field(description="Sub-category id.")],
    ) -> Any:
        client = await get_client()
        return await client.get(f"/sub-categories/{sub_category_id}")

    # ------------------------------------------------------------------ #
    # Skills                                                             #
    # ------------------------------------------------------------------ #

    @mcp.tool(
        name="list_skills",
        description="List all skills (no pagination). Wraps GET /skills/all.",
    )
    async def list_skills() -> Any:
        client = await get_client()
        return await client.get("/skills/all")

    @mcp.tool(
        name="get_skill",
        description="Fetch a single skill by id. Wraps GET /skills/{skill_id}.",
    )
    async def get_skill(
        skill_id: Annotated[int, Field(description="Skill id.")],
    ) -> Any:
        client = await get_client()
        return await client.get(f"/skills/{skill_id}")

    @mcp.tool(
        name="get_skills_by_sub_category",
        description=(
            "Return skills for a sub-category. Wraps "
            "GET /functions/skills-by-category/{sub_category_id}."
        ),
    )
    async def get_skills_by_sub_category(
        sub_category_id: Annotated[int, Field(description="Sub-category id.")],
    ) -> Any:
        client = await get_client()
        return await client.get(f"/functions/skills-by-category/{sub_category_id}")

    @mcp.tool(
        name="search_resources_by_skills",
        description=(
            "Search employees and/or candidates by skills. The backend stores "
            "employee/candidate skills as map_id values pointing to "
            "skill_sub_category_mapping, so this tool accepts map_ids directly "
            "or resolves skill_ids / skill_names through that mapping. Wraps "
            "POST /skills/resource-search."
        ),
    )
    async def search_resources_by_skills(
        resource_type: Annotated[str, Field(description="employee, candidate, or both.")] = "both",
        match_mode: Annotated[
            str, Field(description="any = at least one skill, all = every requested skill.")
        ] = "any",
        map_ids: Annotated[
            list[int] | None,
            Field(description="Exact skill_sub_category_mapping.map_id values to search for."),
        ] = None,
        skill_ids: Annotated[
            list[int] | None,
            Field(description="Skill ids to resolve through skill_sub_category_mapping."),
        ] = None,
        skill_names: Annotated[
            list[str] | None,
            Field(description="Skill names to resolve case-insensitively."),
        ] = None,
        include_inactive_mappings: Annotated[
            bool, Field(description="Include inactive skill-sub-category mappings.")
        ] = False,
        include_inactive_skills: Annotated[
            bool, Field(description="Include inactive skills.")
        ] = False,
        min_skill_experience: Annotated[
            float | None, Field(ge=0, description="Minimum experience for a matched skill.")
        ] = None,
        proficiency_level: Annotated[
            str | None, Field(description="Optional proficiency text filter.")
        ] = None,
        q: Annotated[
            str | None, Field(description="Search employee/candidate name or identifier.")
        ] = None,
        location: Annotated[str | None, Field(description="Location text filter.")] = None,
        min_exp: Annotated[
            float | None, Field(ge=0, description="Minimum overall resource experience.")
        ] = None,
        max_exp: Annotated[
            float | None, Field(ge=0, description="Maximum overall resource experience.")
        ] = None,
        page: Annotated[int, Field(ge=1)] = 1,
        page_size: Annotated[int, Field(ge=1, le=200)] = 20,
    ) -> Any:
        client = await get_client()
        return await client.post(
            "/skills/resource-search",
            json_body={
                "resource_type": resource_type,
                "match_mode": match_mode,
                "map_ids": map_ids or [],
                "skill_ids": skill_ids or [],
                "skill_names": skill_names or [],
                "include_inactive_mappings": include_inactive_mappings,
                "include_inactive_skills": include_inactive_skills,
                "min_skill_experience": min_skill_experience,
                "proficiency_level": proficiency_level,
                "q": q,
                "location": location,
                "min_exp": min_exp,
                "max_exp": max_exp,
                "page": page,
                "page_size": page_size,
            },
        )
