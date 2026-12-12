"""Vercel entrypoint for the authenticated Streamable HTTP MCP server."""

from __future__ import annotations

import hmac
import os

from starlette.responses import Response
from starlette.types import ASGIApp, Receive, Scope, Send

from alpaca_mcp_server.server import build_server


class BearerTokenMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        expected_token = os.environ.get("MCP_AUTH_TOKEN", "")
        if not expected_token:
            response = Response("MCP_AUTH_TOKEN is not configured", status_code=503)
        else:
            authorization = next(
                (
                    value
                    for name, value in scope["headers"]
                    if name.lower() == b"authorization"
                ),
                b"",
            ).decode("latin-1")
            scheme, separator, supplied_token = authorization.partition(" ")
            token_matches = hmac.compare_digest(
                supplied_token.encode("utf-8"), expected_token.encode("utf-8")
            )
            if scheme.lower() != "bearer" or not separator or not token_matches:
                response = Response(
                    "Unauthorized",
                    status_code=401,
                    headers={"WWW-Authenticate": "Bearer"},
                )
            else:
                await self.app(scope, receive, send)
                return

        await response(scope, receive, send)


app = BearerTokenMiddleware(build_server().http_app(path="/mcp", stateless_http=True))
