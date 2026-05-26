"""Reusable prompt templates exposed via MCP.

Prompts are static or lightly parameterised templates that an LLM client can
"insert" as a starting message. They drive the LLM to call the right tools in
a coherent way for high-value workflows.
"""

from __future__ import annotations

from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field


def register_prompts(mcp: FastMCP) -> None:
    """Register all MCP prompts."""

    @mcp.prompt(
        name="triage_new_demand",
        description=(
            "Given a demand id, summarize it and propose the top-5 bench / "
            "external-candidate matches. Drives the LLM through get_demand, "
            "recommend_bench_for_demand and recommend_candidates_for_demand."
        ),
    )
    def triage_new_demand(
        demand_id: Annotated[str, Field(description="Demand id (numeric or UUID).")],
        top_k: Annotated[int, Field(ge=1, le=20, description="How many matches.")] = 5,
    ) -> str:
        return (
            f"You are the staffing copilot for the ZS Demand AI platform.\n\n"
            f"Task: Triage demand `{demand_id}` and recommend who to staff.\n\n"
            f"Steps:\n"
            f"1. Call `get_demand` with `demand_id={demand_id}` to load the role, "
            f"skills, experience range, and priority. (If the id is numeric you "
            f"may need `search_demand_by_request_id` first.)\n"
            f"2. Call `recommend_bench_for_demand` with `top_k={top_k}` to get "
            f"the strongest internal bench matches.\n"
            f"3. Call `recommend_candidates_for_demand` with `top_k={top_k}` for "
            f"external candidate matches.\n"
            f"4. Produce a markdown report with:\n"
            f"   - **Demand summary** (designation, location, skills, no_of_resources, priority).\n"
            f"   - **Top {top_k} bench employees** (name, ns_id, skills, fit reason).\n"
            f"   - **Top {top_k} external candidates** (name, experience, skills, fit reason).\n"
            f"   - **Recommendation**: who to shortlist first and why.\n"
            f"5. Only invoke `shortlist_candidate` if the user explicitly asks."
        )

    @mcp.prompt(
        name="agency_followup_email",
        description=(
            "Draft a follow-up email to an agency about its open demands. Uses "
            "list_agencies and list_agency_demands so the LLM can ground the "
            "email in real, current data."
        ),
    )
    def agency_followup_email(
        agency_name: Annotated[str, Field(description="Name (or close match) of the agency.")],
        tone: Annotated[
            str,
            Field(
                description="Email tone: e.g. friendly, formal, urgent.",
            ),
        ] = "friendly but firm",
    ) -> str:
        return (
            f"You are the agency relationship manager. Draft a follow-up "
            f"email for the agency named '{agency_name}'.\n\n"
            f"Steps:\n"
            f"1. Call `list_agencies` with `q='{agency_name}'` to locate the agency id. "
            f"If multiple matches are returned, choose the active one and confirm "
            f"the choice in the email.\n"
            f"2. Call `list_agency_demands` to enumerate open demands. Filter "
            f"the results in your head to the demands belonging to that agency "
            f"and still in an open / in-progress status.\n"
            f"3. Compose the email with this structure:\n"
            f"   - Subject line: clear and date-aware.\n"
            f"   - Greeting using the agency POC name when available.\n"
            f"   - A bulleted list of open demands (designation, location, no_of_resources, age).\n"
            f"   - A concrete ask (e.g. submit profiles by a specific date).\n"
            f"   - Sign-off.\n"
            f"4. Match the requested tone: '{tone}'.\n"
            f"5. Return the email as a markdown code block; do not send it."
        )

    @mcp.prompt(
        name="weekly_demand_report",
        description=(
            "Generate a weekly markdown report of demand KPIs. Drives the LLM "
            "through dashboard_summary, dashboard_demand_funnel and "
            "dashboard_demand_aging."
        ),
    )
    def weekly_demand_report(
        date_from: Annotated[
            str | None,
            Field(description="ISO date (YYYY-MM-DD) for the start of the window."),
        ] = None,
        date_to: Annotated[
            str | None,
            Field(description="ISO date (YYYY-MM-DD) for the end of the window."),
        ] = None,
    ) -> str:
        window = ""
        if date_from or date_to:
            window = (
                f" Use date_from={date_from or 'unset'} and date_to={date_to or 'unset'} "
                f"when calling the dashboard tools."
            )
        return (
            f"You are the demand operations analyst. Produce a weekly executive "
            f"report.{window}\n\n"
            f"Steps:\n"
            f"1. Call `dashboard_summary` to load top-level KPIs.\n"
            f"2. Call `dashboard_demand_funnel` to load the funnel breakdown.\n"
            f"3. Call `dashboard_demand_aging` to identify ageing demands.\n"
            f"4. Render a markdown report with these sections:\n"
            f"   - **Headline KPIs** (table of {{metric, value, week-over-week change}}).\n"
            f"   - **Funnel** (open -> shortlisted -> offered -> onboarded).\n"
            f"   - **Aging buckets** (0-7, 8-14, 15-30, 30+ days).\n"
            f"   - **Top risks** (ageing demands without recommendations).\n"
            f"   - **Recommended actions** for the coming week.\n"
            f"5. Cite tool outputs inline using `> tool: <name>` quotes."
        )
