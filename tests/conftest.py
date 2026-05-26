"""Shared pytest fixtures.

Tests mock the FastAPI backend with ``respx`` and inject a fresh
``DemandAIClient`` so the singleton in :mod:`demand_ai_mcp.client` never holds
state across tests.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
import respx

from demand_ai_mcp.client import DemandAIClient, set_client
from demand_ai_mcp.config import Settings, get_settings

BASE_URL = "http://testserver"


@pytest.fixture(autouse=True)
def _override_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """Force a deterministic settings object for every test."""
    monkeypatch.setenv("DEMAND_AI_BASE_URL", BASE_URL)
    monkeypatch.setenv("DEMAND_AI_USERNAME", "tester@example.com")
    monkeypatch.setenv("DEMAND_AI_PASSWORD", "s3cret")
    monkeypatch.setenv("DEMAND_AI_MAX_RETRIES", "2")
    monkeypatch.setenv("DEMAND_AI_HTTP_TIMEOUT", "5")
    monkeypatch.setenv("LOG_LEVEL", "WARNING")
    get_settings.cache_clear()


@pytest.fixture
def settings() -> Settings:
    return get_settings()


@pytest_asyncio.fixture
async def mock_api() -> AsyncIterator[respx.MockRouter]:
    """Yield a respx router scoped to the fake base URL."""
    with respx.mock(base_url=BASE_URL, assert_all_called=False) as router:
        yield router


@pytest_asyncio.fixture
async def api_client(settings: Settings) -> AsyncIterator[DemandAIClient]:
    """Provide a fresh client and register it as the singleton.

    The fixture clears the singleton on teardown so each test starts clean.
    """
    client = DemandAIClient(settings=settings)
    set_client(client)
    try:
        yield client
    finally:
        await client.aclose()
        set_client(None)
