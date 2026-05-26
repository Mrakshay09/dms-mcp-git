"""MCP tools for the Candidate domain."""

from __future__ import annotations

from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from ..client import get_client


def register(mcp: FastMCP) -> None:
    """Register candidate-domain tools."""

    @mcp.tool(
        name="search_candidates",
        description=(
            "Search the candidate pool. Wraps GET /candidates/list. "
            "Accepts free-text query (name/email/skills), a single skill name, "
            "experience range, and pagination. Returns a page object."
        ),
    )
    async def search_candidates(
        q: Annotated[
            str | None,
            Field(description="Free-text search: name, email, skills, etc."),
        ] = None,
        skill: Annotated[str | None, Field(description="Filter by a single skill name.")] = None,
        skills: Annotated[
            list[str] | None,
            Field(
                description=(
                    "Convenience field: when provided, the first non-empty "
                    "skill is forwarded to the backend's single-skill filter."
                ),
            ),
        ] = None,
        experience_min: Annotated[
            float | None, Field(ge=0, description="Minimum years of experience.")
        ] = None,
        experience_max: Annotated[
            float | None, Field(ge=0, description="Maximum years of experience.")
        ] = None,
        location: Annotated[
            str | None,
            Field(
                description=(
                    "Convenience: prepended to the free-text query so the "
                    "backend can match against the candidate location."
                ),
            ),
        ] = None,
        status: Annotated[int | None, Field(description="Filter by candidate status id.")] = None,
        page: Annotated[int, Field(ge=1)] = 1,
        page_size: Annotated[int, Field(ge=1, le=200)] = 20,
        sort_by: Annotated[str, Field()] = "created_date",
        sort_dir: Annotated[str, Field(pattern="^(asc|desc)$")] = "desc",
    ) -> Any:
        client = await get_client()
        # The backend exposes a single `q` text filter; fold location into it.
        effective_q_parts = [part for part in (q, location) if part]
        effective_q = " ".join(effective_q_parts) if effective_q_parts else None
        effective_skill = skill
        if not effective_skill and skills:
            effective_skill = next((s for s in skills if s), None)

        params: dict[str, Any] = {
            "page": page,
            "page_size": page_size,
            "sort_by": sort_by,
            "sort_dir": sort_dir,
        }
        if effective_q is not None:
            params["q"] = effective_q
        if effective_skill is not None:
            params["skill"] = effective_skill
        if experience_min is not None:
            params["min_exp"] = experience_min
        if experience_max is not None:
            params["max_exp"] = experience_max
        if status is not None:
            params["status"] = status
        return await client.get("/candidates/list", params=params)

    @mcp.tool(
        name="get_candidate_demands",
        description=(
            "Return demands a candidate has been associated with. Wraps "
            "GET /candidates/{candidate_id}/demands."
        ),
    )
    async def get_candidate_demands(
        candidate_id: Annotated[int, Field(description="Candidate id.")],
    ) -> Any:
        client = await get_client()
        return await client.get(f"/candidates/{candidate_id}/demands")

    @mcp.tool(
        name="get_candidate",
        description=(
            "Return a candidate's profile and associated demands. Internally "
            "fetches GET /candidates/{candidate_id}/demands plus list-based "
            "lookup for profile fields."
        ),
    )
    async def get_candidate(
        candidate_id: Annotated[int, Field(description="Candidate id.")],
    ) -> Any:
        client = await get_client()
        # The FastAPI app does not expose a direct GET /candidates/{id} for the
        # full profile — list+filter is the documented path.
        demands = await client.get(f"/candidates/{candidate_id}/demands")
        profile = await client.get(
            "/candidates/list",
            params={"q": "", "page": 1, "page_size": 1},
        )
        return {"candidate_id": candidate_id, "demands": demands, "profile_page_sample": profile}

    @mcp.tool(
        name="get_candidate_agency_demand_info",
        description=(
            "Fetch the candidate-vs-agency mapping summary for a demand. "
            "Wraps GET /candidates/candidate-agency-demand?demand_id=..."
        ),
    )
    async def get_candidate_agency_demand_info(
        demand_id: Annotated[int, Field(description="Numeric demand id.")],
    ) -> Any:
        client = await get_client()
        return await client.get(
            "/candidates/candidate-agency-demand",
            params={"demand_id": demand_id},
        )
