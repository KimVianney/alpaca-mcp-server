"""Hosted (serverless) ASGI app tests: fail-closed config and secret-path routing."""

from typing import Any

import httpx
import pytest

from alpaca_mcp_server.hosted import HostedConfigError, create_app

SECRET = "s3cret-path-0123456789abcdefghijklmnop"
HOST = "alpaca-mcp.vercel.app"
MCP_HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
}
INITIALIZE = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-03-26",
        "capabilities": {},
        "clientInfo": {"name": "test", "version": "0"},
    },
}


@pytest.fixture
def hosted_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ALPACA_API_KEY", "test-key")
    monkeypatch.setenv("ALPACA_SECRET_KEY", "test-secret")
    monkeypatch.setenv("MCP_PATH_SECRET", SECRET)
    monkeypatch.setenv("VERCEL_PROJECT_PRODUCTION_URL", HOST)
    monkeypatch.delenv("ALPACA_PAPER_TRADE", raising=False)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("MCP_PATH_SECRET", None),
        ("MCP_PATH_SECRET", "too-short"),
        ("MCP_PATH_SECRET", "has/slash-0123456789abcdefghijklmnopqrstuv"),
        ("ALPACA_API_KEY", None),
        ("ALPACA_SECRET_KEY", None),
        ("ALPACA_PAPER_TRADE", "false"),
    ],
)
def test_create_app_fails_closed(
    hosted_env: None, monkeypatch: pytest.MonkeyPatch, name: str, value: str | None
) -> None:
    if value is None:
        monkeypatch.delenv(name)
    else:
        monkeypatch.setenv(name, value)

    with pytest.raises(HostedConfigError):
        create_app()


async def _post(app: Any, path: str, **kwargs: Any) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url=f"https://{HOST}") as client:
        return await client.post(path, **kwargs)


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["/mcp", "/", f"/{SECRET[:-1]}x/mcp", f"/{SECRET}"])
async def test_paths_without_the_secret_are_not_found(hosted_env: None, path: str) -> None:
    response = await _post(create_app(), path, headers=MCP_HEADERS, json=INITIALIZE)

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_untrusted_host_is_rejected(hosted_env: None) -> None:
    response = await _post(
        create_app(),
        f"/{SECRET}/mcp",
        headers={**MCP_HEADERS, "Host": "attacker.example"},
        json=INITIALIZE,
    )

    assert response.status_code == 421


@pytest.mark.asyncio
async def test_secret_path_serves_mcp_without_a_session(hosted_env: None) -> None:
    # No lifespan events are sent here, as on a serverless host that skips them.
    transport = httpx.ASGITransport(app=create_app())
    async with httpx.AsyncClient(transport=transport, base_url=f"https://{HOST}") as client:
        init = await client.post(f"/{SECRET}/mcp", headers=MCP_HEADERS, json=INITIALIZE)
        # Stateless: a second request carries no session id and still works.
        tools = await client.post(
            f"/{SECRET}/mcp",
            headers=MCP_HEADERS,
            json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        )

    assert init.status_code == 200, init.text
    assert init.json()["result"]["serverInfo"]["name"] == "Alpaca MCP Server"
    assert "mcp-session-id" not in init.headers
    assert tools.status_code == 200, tools.text
    names = {tool["name"] for tool in tools.json()["result"]["tools"]}
    assert "get_account_info" in names


def test_app_survives_a_new_event_loop_per_request(hosted_env: None) -> None:
    import asyncio

    app = create_app()

    async def initialize() -> int:
        return (await _post(app, f"/{SECRET}/mcp", headers=MCP_HEADERS, json=INITIALIZE)).status_code

    assert asyncio.run(initialize()) == 200
    assert asyncio.run(initialize()) == 200
