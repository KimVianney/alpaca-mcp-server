"""
ASGI entry point for serverless hosting (Vercel).

The CLI starts its own HTTP server; serverless platforms import an ASGI app
instead. The hosted endpoint has no OAuth or header auth, so it is served only
under a secret URL path and refuses to start unless it is locked down:

- ``MCP_PATH_SECRET`` must be set (32+ URL-safe characters); the endpoint is
  ``/<secret>/mcp`` and every other path returns 404.
- Only the paper trading API is allowed.
"""

from __future__ import annotations

import asyncio
import os
import re
from collections.abc import Awaitable, Callable, MutableMapping
from typing import Any

import fastmcp

Scope = MutableMapping[str, Any]
Receive = Callable[[], Awaitable[MutableMapping[str, Any]]]
Send = Callable[[MutableMapping[str, Any]], Awaitable[None]]

MIN_SECRET_LENGTH = 32
_SECRET_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")
_TRUTHY = ("true", "1", "yes")

# Bare hostnames Vercel exposes for the deployment (no scheme).
_VERCEL_HOST_ENV_VARS = (
    "VERCEL_PROJECT_PRODUCTION_URL",
    "VERCEL_URL",
    "VERCEL_BRANCH_URL",
)


class HostedConfigError(RuntimeError):
    """The hosted app is not configured safely and must not start."""


def _path_secret() -> str:
    secret = os.environ.get("MCP_PATH_SECRET", "").strip()
    if not secret:
        raise HostedConfigError(
            "MCP_PATH_SECRET must be set; the hosted endpoint is never served without it."
        )
    if len(secret) < MIN_SECRET_LENGTH:
        raise HostedConfigError(
            f"MCP_PATH_SECRET must be at least {MIN_SECRET_LENGTH} characters."
        )
    if not _SECRET_PATTERN.fullmatch(secret):
        raise HostedConfigError(
            "MCP_PATH_SECRET may only contain letters, digits, '-' and '_'."
        )
    return secret


def _require_paper_credentials() -> None:
    if not os.environ.get("ALPACA_API_KEY") or not os.environ.get("ALPACA_SECRET_KEY"):
        raise HostedConfigError("ALPACA_API_KEY and ALPACA_SECRET_KEY must be set.")
    if os.environ.get("ALPACA_PAPER_TRADE", "true").lower() not in _TRUTHY:
        raise HostedConfigError(
            "The hosted endpoint only supports paper trading; "
            "unset ALPACA_PAPER_TRADE or set it to true."
        )


def _allowed_hosts() -> list[str]:
    hosts: list[str] = []
    for name in _VERCEL_HOST_ENV_VARS:
        value = os.environ.get(name, "").strip()
        if value:
            hosts.append(value)
    # FASTMCP_HTTP_ALLOWED_HOSTS (custom domains), same variable the Helm chart sets.
    hosts.extend(fastmcp.settings.http_allowed_hosts or [])
    return list(dict.fromkeys(hosts))


def _build_mcp_app() -> Any:
    secret = _path_secret()
    _require_paper_credentials()

    from .server import build_server

    return build_server().http_app(
        path=f"/{secret}/mcp",
        # Serverless instances share no memory, so no MCP session can be kept.
        stateless_http=True,
        json_response=True,
        host_origin_protection=True,
        allowed_hosts=_allowed_hosts(),
    )


class HostedApp:
    """Serve the MCP app whether or not the host runs the ASGI lifespan.

    FastMCP's HTTP transport only works inside its lifespan. Servers such as
    uvicorn send lifespan events; a serverless runtime may not, and may use a
    fresh event loop per invocation. When no lifespan event has been seen, the
    lifespan is entered in a background task on first request, and the app is
    rebuilt if the event loop changes (the transport cannot be restarted).
    """

    def __init__(self) -> None:
        self._app = _build_mcp_app()
        self._host_managed = False
        self._loop: asyncio.AbstractEventLoop | None = None
        self._runner: asyncio.Task[None] | None = None

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            self._host_managed = True
        elif not self._host_managed:
            await self._ensure_started()
        await self._app(scope, receive, send)

    async def _ensure_started(self) -> None:
        loop = asyncio.get_running_loop()
        if self._loop is loop and self._runner is not None and not self._runner.done():
            return
        if self._loop is not None:
            self._app = _build_mcp_app()
        self._loop = loop
        started: asyncio.Future[None] = loop.create_future()
        self._runner = loop.create_task(self._run_lifespan(self._app, started))
        await started

    @staticmethod
    async def _run_lifespan(app: Any, started: asyncio.Future[None]) -> None:
        try:
            async with app.router.lifespan_context(app):
                started.set_result(None)
                await asyncio.Event().wait()
        except BaseException as exc:
            if not started.done():
                started.set_exception(exc)
            raise


def create_app() -> HostedApp:
    """Build the stateless ASGI app served at ``/<MCP_PATH_SECRET>/mcp``."""
    return HostedApp()
