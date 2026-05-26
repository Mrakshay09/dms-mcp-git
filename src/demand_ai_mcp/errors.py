"""Custom error types raised by the MCP layer.

We surface :class:`DemandAIToolError` from tools; the MCP runtime turns it
into a structured tool error payload, which is what LLM clients see and reason
about.
"""

from __future__ import annotations

from typing import Any


class DemandAIError(Exception):
    """Base class for all errors raised by this package."""


class AuthenticationError(DemandAIError):
    """Raised when ``/auth/login`` fails or no credentials are configured."""


class DemandAIToolError(DemandAIError):
    """Tool-friendly error with HTTP context.

    The string representation includes the HTTP status, the FastAPI message,
    and any underlying response body so the LLM can self-correct.
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        body: Any | None = None,
        method: str | None = None,
        url: str | None = None,
    ) -> None:
        self.status_code = status_code
        self.body = body
        self.method = method
        self.url = url
        details = [message]
        if status_code is not None:
            details.append(f"status_code={status_code}")
        if method and url:
            details.append(f"request={method} {url}")
        if body is not None:
            details.append(f"body={body!r}")
        super().__init__(" | ".join(details))
