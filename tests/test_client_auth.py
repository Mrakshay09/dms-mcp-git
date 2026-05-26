"""Authentication and retry behaviour of :class:`DemandAIClient`."""

from __future__ import annotations

import httpx
import pytest
import respx

from demand_ai_mcp.client import DemandAIClient
from demand_ai_mcp.errors import AuthenticationError, DemandAIToolError

pytestmark = pytest.mark.asyncio


async def test_login_called_once_and_token_cached(
    api_client: DemandAIClient, mock_api: respx.MockRouter
) -> None:
    login = mock_api.post("/auth/login").mock(
        return_value=httpx.Response(200, json={"access_token": "abc", "token_type": "bearer"})
    )
    list_route = mock_api.get("/demands/pending_list").mock(
        return_value=httpx.Response(200, json={"success": True, "message": "ok", "data": []})
    )

    await api_client.get("/demands/pending_list")
    await api_client.get("/demands/pending_list")

    assert login.call_count == 1, "should login exactly once and cache the token"
    assert list_route.call_count == 2
    auth_headers = [req.headers.get("Authorization") for req, _ in list_route.calls]
    assert auth_headers == ["Bearer abc", "Bearer abc"]


async def test_refreshes_token_on_401(
    api_client: DemandAIClient, mock_api: respx.MockRouter
) -> None:
    mock_api.post("/auth/login").mock(
        side_effect=[
            httpx.Response(200, json={"access_token": "old", "token_type": "bearer"}),
            httpx.Response(200, json={"access_token": "new", "token_type": "bearer"}),
        ]
    )
    protected = mock_api.get("/demands/pending_list").mock(
        side_effect=[
            httpx.Response(401, json={"detail": "Token expired"}),
            httpx.Response(200, json={"success": True, "message": "ok", "data": ["d1"]}),
        ]
    )

    payload = await api_client.get("/demands/pending_list")

    assert payload == {"success": True, "message": "ok", "data": ["d1"]}
    assert protected.call_count == 2
    # First call used the old token, second the refreshed one.
    headers = [req.headers.get("Authorization") for req, _ in protected.calls]
    assert headers == ["Bearer old", "Bearer new"]


async def test_missing_credentials_raises_authentication_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("DEMAND_AI_USERNAME", raising=False)
    monkeypatch.delenv("DEMAND_AI_PASSWORD", raising=False)
    from demand_ai_mcp.config import get_settings as _gs

    _gs.cache_clear()
    client = DemandAIClient()
    try:
        with pytest.raises(AuthenticationError):
            await client.get("/demands/pending_list")
    finally:
        await client.aclose()


async def test_5xx_is_retried_then_succeeds(
    api_client: DemandAIClient, mock_api: respx.MockRouter
) -> None:
    mock_api.post("/auth/login").mock(
        return_value=httpx.Response(200, json={"access_token": "tok", "token_type": "bearer"})
    )
    flapping = mock_api.get("/demands/pending_list").mock(
        side_effect=[
            httpx.Response(503, json={"detail": "temporary"}),
            httpx.Response(200, json={"success": True, "message": "ok", "data": []}),
        ]
    )

    payload = await api_client.get("/demands/pending_list")
    assert payload == {"success": True, "message": "ok", "data": []}
    assert flapping.call_count == 2


async def test_4xx_raises_tool_error(
    api_client: DemandAIClient, mock_api: respx.MockRouter
) -> None:
    mock_api.post("/auth/login").mock(
        return_value=httpx.Response(200, json={"access_token": "tok", "token_type": "bearer"})
    )
    mock_api.get("/demands/does-not-exist").mock(
        return_value=httpx.Response(404, json={"detail": "Demand not found"})
    )

    with pytest.raises(DemandAIToolError) as excinfo:
        await api_client.get("/demands/does-not-exist")
    assert excinfo.value.status_code == 404
    assert excinfo.value.body == {"detail": "Demand not found"}
