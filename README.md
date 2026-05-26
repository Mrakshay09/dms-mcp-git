# ZS Demand AI – Model Context Protocol (MCP) server

This package (`demand-ai-mcp`) wraps the **ZS Demand AI** FastAPI platform
(located at `../zs-demand-ai/`) as an [MCP](https://modelcontextprotocol.io)
server so MCP-compatible clients — Cursor, Claude Desktop, the MCP Inspector,
custom Python/TypeScript clients — can drive the platform with natural
language.

The MCP server does **not** access the database directly. It calls the
FastAPI app over HTTP and re-exposes the endpoints as well-typed tools, a
small set of resources, and a few high-value prompt templates.

---

## What this server wraps

| MCP module | FastAPI routes wrapped |
|---|---|
| `tools/demand.py` | `/demands/pending_list`, `/demands/{demand_id}`, `/demands/by_demand_request_id`, `/demands/manual`, `/demands/update_demand_status`, `/DemandAgencyMapping/add_demand_agency_mapping` |
| `tools/agency.py` | `/agencies/`, `/agencies/listing`, `/agencies/agency/client-demands`, `/agencies/demands/{demand_id}/positions`, `/agency-demand/*`, `/agency-demand-candidate-mapping/*` |
| `tools/client.py` | `/clients/`, `/clients/listing`, `/client-agency-mapping/{client_id}` |
| `tools/candidate.py` | `/candidates/list`, `/candidates/{candidate_id}/demands`, `/candidates/candidate-agency-demand` |
| `tools/shortlisting.py` | `/shortlisting/`, `/shortlisting/list`, `/shortlisting/{id}/status` |
| `tools/dashboard.py` | `/dashboard/`, `/dashboard/demand_aging`, `/dashboard/active_demands`, `/dashboard/top_ten`, `/dashboard/candidate_performance` |
| `tools/bench_recommendation.py` | `/batch-recommendation/employee-skill-match-recommendations`, `/batch-recommendation/candidate-skill-match-recommendations` |
| `tools/employee.py` | `/employees/` (list with filters) |
| `tools/users.py` | `/users/`, `/users/{user_id}` |
| `tools/configuration.py` | `/functions/*`, `/sub-functions/*`, `/sub-categories/*`, `/skills/*`, `/skills/resource-search` |

Resources:

- `demand://{demand_id}` – full JSON for a single demand.
- `candidate://{candidate_id}` – candidate snapshot + associated demands.
- `dashboard://summary` – cached dashboard KPI snapshot (TTL = `DEMAND_AI_CACHE_TTL`).

Prompts:

- `triage_new_demand` – summarise a demand and suggest top-K bench + external matches.
- `agency_followup_email` – draft a follow-up email to a specific agency about open demands.
- `weekly_demand_report` – produce a weekly markdown report from dashboard data.

---

## Install

The package targets Python 3.12+. Either `pip` or [`uv`](https://github.com/astral-sh/uv)
work.

```bash
# from this directory (zs-demand-ai-mcp/)
python -m venv .venv
.\.venv\Scripts\activate           # PowerShell: .\.venv\Scripts\Activate.ps1
pip install -e .                   # or:  uv pip install -e .
pip install -e ".[dev]"            # to also install tests/lint deps
```

Authenticate the server by copying the example env file and filling in
credentials of a service account that has the API access you want LLMs to
exercise:

```bash
cp .env.example .env
# edit DEMAND_AI_USERNAME / DEMAND_AI_PASSWORD / DEMAND_AI_BASE_URL
```

---

## Environment variables

| Variable | Default | Description |
|---|---|---|
| `DEMAND_AI_BASE_URL` | `http://localhost:8000` | Base URL of the FastAPI app. |
| `DEMAND_AI_USERNAME` | _(unset)_ | Username used for `POST /auth/login`. Required for authenticated tools. |
| `DEMAND_AI_PASSWORD` | _(unset)_ | Password used for `POST /auth/login`. Required for authenticated tools. |
| `DEMAND_AI_HTTP_TIMEOUT` | `30` | Per-request HTTP timeout in seconds. |
| `DEMAND_AI_MAX_RETRIES` | `3` | Retry attempts on 5xx / network errors (exponential backoff). |
| `DEMAND_AI_CACHE_TTL` | `60` | TTL (seconds) for cached MCP resources (e.g. `dashboard://summary`). |
| `LOG_LEVEL` | `INFO` | `DEBUG` / `INFO` / `WARNING` / `ERROR`. |
| `LOG_FORMAT` | `json` | `json` for machine output, `console` for colourised dev output. |

The server logs to **stderr** so it never interferes with the stdio MCP
transport.

---

## Run locally

### stdio (default — used by Cursor / Claude Desktop)

```bash
# the FastAPI app must be running first
uvicorn src.app.main:app --reload --port 8000           # in zs-demand-ai/
demand-ai-mcp                                            # in zs-demand-ai-mcp/
```

### Streamable HTTP (for remote clients)

```bash
demand-ai-mcp --transport http --host 0.0.0.0 --port 8765
```

### Discovery via the MCP Inspector

```bash
mcp dev src/demand_ai_mcp/server.py
```

Once the inspector opens, every tool, resource and prompt listed above
should appear with its full JSON schema.

---

## Cursor configuration

Add the snippet below to your Cursor MCP configuration
(`~/.cursor/mcp.json` on macOS/Linux, `%USERPROFILE%\.cursor\mcp.json` on
Windows):

```json
{
  "mcpServers": {
    "demand-ai": {
      "command": "demand-ai-mcp",
      "env": {
        "DEMAND_AI_BASE_URL": "http://localhost:8000",
        "DEMAND_AI_USERNAME": "your-service-account@example.com",
        "DEMAND_AI_PASSWORD": "your-password"
      }
    }
  }
}
```

If `demand-ai-mcp` is not on your `PATH`, point `command` at the venv
absolute path, e.g.
`C:\Users\<you>\Desktop\az-dms\zs-demand-ai-mcp\.venv\Scripts\demand-ai-mcp.exe`.

---

## Claude Desktop configuration

Edit `claude_desktop_config.json` (location depends on your OS — see Anthropic's
docs) and add:

```json
{
  "mcpServers": {
    "demand-ai": {
      "command": "demand-ai-mcp",
      "args": [],
      "env": {
        "DEMAND_AI_BASE_URL": "http://localhost:8000",
        "DEMAND_AI_USERNAME": "your-service-account@example.com",
        "DEMAND_AI_PASSWORD": "your-password"
      }
    }
  }
}
```

Restart Claude Desktop after editing the file.

---

## Example prompts

Once the server is connected to your client, the LLM can drive it with
natural language. A few examples:

- "List all pending demands for client 5 sorted by oldest first."
- "Create a manual demand for client 10: Senior Data Engineer in Bengaluru, 2 positions, P1 priority, starting next Monday."
- "Show me the top 5 bench employees matching demand 42."
- "Search candidates with Python and FastAPI experience between 3 and 7 years located in Pune."
- "Search both employees and candidates who have all of these skills: Python and FastAPI."
- "Use `search_resources_by_skills` with `map_ids=[12, 18]`, `match_mode=all`, and `resource_type=both`."
- "Shortlist candidate 17 against position 3 of demand 42 with status 'In Progress'."
- "Give me this week's demand funnel and ageing report."
- "Draft a follow-up email to ACME Staffing about their open demands."
- "Use the `triage_new_demand` prompt for demand `abc-123-uuid` with top_k=5."

Each example corresponds to one (or a chain of) MCP tool calls; you can
inspect what the LLM did by reading the server logs (`LOG_LEVEL=DEBUG` for
maximum detail).

---

## Troubleshooting

**`AuthenticationError: DEMAND_AI_USERNAME / DEMAND_AI_PASSWORD are not configured`**
Set the env vars in your client config (`mcp.json` / Claude config) or in a
`.env` file next to the package.

**Repeated 401 responses / "Token expired" loop**
Confirm the credentials work directly:
`curl -X POST http://localhost:8000/auth/login -d "username=...&password=..."`.
The MCP server caches the JWT and refreshes it once on a 401; if the
refreshed token also fails, the underlying account is wrong or disabled.

**`Connection refused` / `Network error during /auth/login`**
The FastAPI app must be reachable at `DEMAND_AI_BASE_URL`. Start it with
`uvicorn src.app.main:app --port 8000` from the `zs-demand-ai/` directory.

**Tools are missing from Cursor / Claude**
Run `mcp dev src/demand_ai_mcp/server.py` to confirm the server boots and
lists tools. Errors during boot are printed to stderr.

**Long FastAPI responses time out**
Increase `DEMAND_AI_HTTP_TIMEOUT` (default 30 s). Recommendation tools that
hit the recommendation engine may need 60–120 s on cold caches.

---

## Development

```bash
pip install -e ".[dev]"
ruff check .
ruff format --check .
mypy src
pytest -q
```

Tests use `respx` to mock the FastAPI backend, so they do **not** require a
running Demand AI server.

---

## Assumptions documented for the LLM

- **Auth uses OAuth2 password flow**: `POST /auth/login` accepts
  `application/x-www-form-urlencoded` with `username` / `password` and returns
  `{access_token, token_type}`. We send `Authorization: Bearer <token>` on
  every subsequent call.
- **Most responses are wrapped** in `{success, message, data}`. Tools pass the
  payload through unchanged so the LLM can read the message text alongside
  the data.
- **`/candidates/` does not expose a direct `GET /candidates/{id}`** — the
  `get_candidate` tool composes data from the candidate-demands and the
  list-search endpoints. Treat the returned `profile_page_sample` as a small
  illustrative slice, not authoritative.
- **Bench / candidate recommendation endpoints** return all matches; the
  `top_k` parameter is enforced client-side in the MCP layer.
- **Shortlisting "notes"** are accepted by the tool for forward compatibility
  but the backend currently has no `notes` column, so notes are returned in
  the tool's response payload only.
