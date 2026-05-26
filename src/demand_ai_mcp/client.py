"""Authenticated HTTP client for the ZS Demand AI FastAPI app.

Responsibilities:

* Holds a long-lived :class:`httpx.AsyncClient`.
* Obtains a JWT from ``POST /auth/login`` (OAuth2 password form) and caches it.
* Refreshes the token on a 401 response and retries the original request.
* Retries transient failures (network errors, 5xx) with exponential backoff
  via ``tenacity``.
* Converts FastAPI error responses into :class:`DemandAIToolError` with
  status / body included so LLM clients can self-correct.

The single :class:`DemandAIClient` instance is created at server start-up and
shared by every tool through :func:`get_client`.
"""

from __future__ import annotations

import asyncio
import json
from types import TracebackType
from typing import Any, Self

import httpx
from tenacity import (
    AsyncRetrying,
    RetryError,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from .config import Settings, get_settings
from .errors import AuthenticationError, DemandAIToolError
from .logging_config import get_logger

logger = get_logger(__name__)


class DemandAIClient:
    """Authenticated, retrying HTTP client for the Demand AI FastAPI app."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._client = httpx.AsyncClient(
            base_url=self._settings.base_url,
            timeout=self._settings.demand_ai_http_timeout,
            headers={"Accept": "application/json"},
        )
        self._token: str | None = None
        self._token_lock = asyncio.Lock()

    # ------------------------------------------------------------------ #
    # Lifecycle                                                          #
    # ------------------------------------------------------------------ #

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Close the underlying httpx client."""
        await self._client.aclose()

    # ------------------------------------------------------------------ #
    # Authentication                                                     #
    # ------------------------------------------------------------------ #

    async def _login(self) -> str:
        """Obtain a fresh JWT from ``POST /auth/login``."""
        if not self._settings.demand_ai_username or not self._settings.demand_ai_password:
            raise AuthenticationError(
                "DEMAND_AI_USERNAME / DEMAND_AI_PASSWORD are not configured. "
                "Set them in the environment or .env file."
            )

        payload = {
            "username": self._settings.demand_ai_username,
            "password": self._settings.demand_ai_password.get_secret_value(),
            "grant_type": "password",
        }
        logger.info("auth.login.request", url="/auth/login")
        try:
            response = await self._client.post(
                "/auth/login",
                data=payload,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
        except httpx.RequestError as exc:
            raise AuthenticationError(f"Network error during /auth/login: {exc}") from exc

        if response.status_code != 200:
            raise AuthenticationError(
                f"/auth/login failed (status={response.status_code}): {_safe_body(response)}"
            )

        body = response.json()
        token = body.get("access_token") if isinstance(body, dict) else None
        if not isinstance(token, str) or not token:
            raise AuthenticationError("/auth/login response did not contain a string access_token")
        logger.info("auth.login.success")
        return token

    async def _ensure_token(self, *, force: bool = False) -> str:
        """Return a usable JWT, fetching one if missing or ``force`` is True."""
        async with self._token_lock:
            if self._token is None or force:
                self._token = await self._login()
            return self._token

    async def invalidate_token(self) -> None:
        """Drop the cached token, forcing a re-login on the next call."""
        async with self._token_lock:
            self._token = None

    # ------------------------------------------------------------------ #
    # Request plumbing                                                   #
    # ------------------------------------------------------------------ #

    async def _do_request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, Any] | None,
        json_body: Any | None,
        token: str,
        auth_required: bool,
    ) -> httpx.Response:
        headers: dict[str, str] = {}
        if auth_required:
            headers["Authorization"] = f"Bearer {token}"
        return await self._client.request(
            method,
            url,
            params=params,
            json=json_body,
            headers=headers,
        )

    async def request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any | None = None,
        auth_required: bool = True,
    ) -> Any:
        """Execute an HTTP request and return the decoded JSON body.

        On 401 the cached JWT is refreshed once and the request is retried.
        5xx and network failures are retried with exponential backoff per
        ``DEMAND_AI_MAX_RETRIES``.
        """
        token = await self._ensure_token() if auth_required else ""
        method_upper = method.upper()

        async def _attempt() -> httpx.Response:
            return await self._do_request(
                method_upper,
                url,
                params=params,
                json_body=json_body,
                token=token,
                auth_required=auth_required,
            )

        retryer = AsyncRetrying(
            stop=stop_after_attempt(max(1, self._settings.demand_ai_max_retries)),
            wait=wait_exponential(multiplier=0.5, min=0.5, max=8.0),
            retry=retry_if_exception_type((httpx.RequestError, _Transient5xxError)),
            reraise=True,
        )

        response: httpx.Response | None = None
        try:
            async for attempt in retryer:
                with attempt:
                    candidate = await _attempt()
                    if 500 <= candidate.status_code < 600:
                        raise _Transient5xxError(candidate)
                    response = candidate
        except RetryError as exc:  # pragma: no cover - tenacity wraps last error
            inner = exc.last_attempt.exception() if exc.last_attempt else exc
            raise DemandAIToolError(
                "Demand AI request failed after retries",
                method=method_upper,
                url=url,
            ) from (inner or exc)
        except _Transient5xxError as exc:
            response = exc.response

        assert response is not None  # tenacity guarantees a response or an exception

        # One-shot re-auth on 401.
        if auth_required and response.status_code == 401:
            logger.warning(
                "auth.token.refresh",
                method=method_upper,
                url=url,
                status=response.status_code,
            )
            new_token = await self._ensure_token(force=True)
            response = await self._do_request(
                method_upper,
                url,
                params=params,
                json_body=json_body,
                token=new_token,
                auth_required=True,
            )

        return self._decode(response, method=method_upper, url=url)

    # ------------------------------------------------------------------ #
    # Convenience wrappers                                               #
    # ------------------------------------------------------------------ #

    async def get(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        auth_required: bool = True,
    ) -> Any:
        return await self.request("GET", url, params=params, auth_required=auth_required)

    async def post(
        self,
        url: str,
        *,
        json_body: Any | None = None,
        params: dict[str, Any] | None = None,
        auth_required: bool = True,
    ) -> Any:
        return await self.request(
            "POST", url, params=params, json_body=json_body, auth_required=auth_required
        )

    async def put(
        self,
        url: str,
        *,
        json_body: Any | None = None,
        params: dict[str, Any] | None = None,
        auth_required: bool = True,
    ) -> Any:
        return await self.request(
            "PUT", url, params=params, json_body=json_body, auth_required=auth_required
        )

    async def patch(
        self,
        url: str,
        *,
        json_body: Any | None = None,
        params: dict[str, Any] | None = None,
        auth_required: bool = True,
    ) -> Any:
        return await self.request(
            "PATCH", url, params=params, json_body=json_body, auth_required=auth_required
        )

    async def delete(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        auth_required: bool = True,
    ) -> Any:
        return await self.request("DELETE", url, params=params, auth_required=auth_required)

    # ------------------------------------------------------------------ #
    # Helpers                                                            #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _decode(response: httpx.Response, *, method: str, url: str) -> Any:
        body = _safe_body(response)
        if response.status_code >= 400:
            raise DemandAIToolError(
                f"Demand AI returned HTTP {response.status_code} for {method} {url}",
                status_code=response.status_code,
                body=body,
                method=method,
                url=url,
            )
        return body


class _Transient5xxError(Exception):
    """Internal marker exception used to retry 5xx responses with tenacity."""

    def __init__(self, response: httpx.Response) -> None:
        self.response = response
        super().__init__(f"transient {response.status_code}")


def _safe_body(response: httpx.Response) -> Any:
    """Best-effort JSON decode; fall back to text."""
    try:
        return response.json()
    except (json.JSONDecodeError, ValueError):
        return response.text


# ---------------------------------------------------------------------- #
# Singleton accessor used by tools                                       #
# ---------------------------------------------------------------------- #

_client: DemandAIClient | None = None
_client_lock = asyncio.Lock()


async def get_client() -> DemandAIClient:
    """Return a process-wide :class:`DemandAIClient`, creating it lazily."""
    global _client
    async with _client_lock:
        if _client is None:
            _client = DemandAIClient()
        return _client


async def close_client() -> None:
    """Close and drop the singleton client (used during shutdown / tests)."""
    global _client
    async with _client_lock:
        if _client is not None:
            await _client.aclose()
            _client = None


def set_client(client: DemandAIClient | None) -> None:
    """Inject a client (used by tests). Pass ``None`` to clear."""
    global _client
    _client = client
