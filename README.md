<p align="center">
  <img src="https://raw.githubusercontent.com/alpacahq/alpaca-mcp-server/main/assets/01-primary-alpaca-logo.png" alt="Alpaca logo" width="220">
</p>

<div align="center">

<a href="https://x.com/alpacahq?lang=en" target="_blank"><img src="https://img.shields.io/badge/X-DCDCDC?logo=x&logoColor=000" alt="X"></a>
<a href="https://www.reddit.com/r/alpacamarkets/" target="_blank"><img src="https://img.shields.io/badge/Reddit-DCDCDC?logo=reddit&logoColor=000" alt="Reddit"></a>
<a href="https://alpaca.markets/slack" target="_blank"><img src="https://img.shields.io/badge/Slack-DCDCDC?logo=slack&logoColor=000" alt="Slack"></a>
<a href="https://www.linkedin.com/company/alpacamarkets/" target="_blank"><img src="https://img.shields.io/badge/LinkedIn-DCDCDC" alt="LinkedIn"></a>
<a href="https://forum.alpaca.markets/" target="_blank"><img src="https://img.shields.io/badge/Docs-DCDCDC" alt="Docs"></a>
<a href="https://alpaca.markets/sdks/python/" target="_blank"><img src="https://img.shields.io/badge/Python_SDK-DCDCDC?logo=python&logoColor=000" alt="Python SDK"></a>

</div>

<p align="center">
  A comprehensive Model Context Protocol (MCP) server for Alpaca's Trading API. Enable natural language trading operations through AI assistants like Claude, Cursor, and VS Code. Supports stocks, options, crypto, portfolio management, and real-time market data.
</p>

> **Alpaca MCP Server v2 is here.** This version is a complete rewrite built with FastMCP and OpenAPI. If you're upgrading from v1, please read the [Upgrade Guide](#upgrading-from-v1) — tool names, parameters, and configuration have changed.

## Table of Contents

- [Upgrading from V1](#upgrading-from-v1)
- [Prerequisites](#prerequisites)
- [Getting Your API Keys](#getting-your-api-keys)
- [Setup](#setup)
- [Configuration](#configuration)
- [Features](#features)
- [Example Prompts](#example-prompts)
- [Available Tools](#available-tools)
- [Testing](#testing)
- [Project Structure](#project-structure)
- [Troubleshooting](#troubleshooting)
- [Disclosure](#disclosure)

---

## Upgrading from V1

V2 is a **complete rewrite** built with FastMCP and OpenAPI. **None of the V1 tools exist in V2** — tool names, parameters, and schemas have changed. You cannot use V2 as a drop-in replacement if your setup depends on specific V1 tool names or parameters.

### What changes


| Aspect             | V1                                     | V2                                                                                           |
| ------------------ | -------------------------------------- | -------------------------------------------------------------------------------------------- |
| **Tool names**     | Hand-crafted (e.g. `get_account_info`) | Spec-derived with overrides (e.g. `get_account_info` — names may overlap but schemas differ) |
| **Parameters**     | Custom schemas                         | Aligned with Alpaca API specs                                                                |
| **Configuration**  | `.env` + `init` command                | Env vars in MCP client config only                                                           |
| **Tool filtering** | Not supported                          | `ALPACA_TOOLSETS` env var                                                                    |
| **Whitelisting**   | Not supported                          | Use `ALPACA_TOOLSETS` to restrict tools                                                      |


### How to avoid V1-style usage in V2

MCP clients discover tools dynamically from the server. There is no config file where you "whitelist" tool names — the client gets whatever tools the server exposes. To avoid your client or AI assistant using V2 incorrectly:

1. **Do not reuse V1 config** — Treat V2 as a new server. Update your MCP client config with the new command/args; remove any `.env` or `init`-based setup.
2. **Clear tool caches** — Restart your MCP client (Claude Desktop, Cursor, VS Code, etc.) after switching so it fetches the new tool list instead of using a stale one.
3. **Start a fresh chat/session** — Existing conversations may have cached references to old tool names. Start a new chat so the LLM sees the current V2 tools and their schemas.
4. **Update custom instructions and rules** — If you have Cursor rules, Claude instructions, or other prompts that mention specific V1 tool names (e.g. "use `get_account_info`"), update them to match V2 tool names or remove those references and let the LLM discover tools from context.
5. **Restrict tools with** `ALPACA_TOOLSETS` — If you previously limited which capabilities your assistant could use, V2 supports server-side filtering via the `ALPACA_TOOLSETS` env var. See [Configuration > Toolset Filtering](#toolset-filtering) for the list of toolsets.

### Summary

Assume **no backward compatibility** with V1. Reconfigure your MCP client for V2, restart it, and use a fresh session. Check the [Available Tools](#available-tools) section for the current tool list.

### If you had custom V1 workflows

If you documented allowed tools, wrote scripts that call tools by name, or built prompts around specific V1 tool/parameter shapes — treat them as obsolete. Recreate them using the [Available Tools](#available-tools) listed below and the current parameter schemas exposed by the server.

### Staying on V1

If you need to stay on V1, pin to the last V1 release (e.g. `uvx alpaca-mcp-server==1.x.x serve`) in your MCP client config. V1 remains available on PyPI for existing setups.

---

## Prerequisites

- **Python 3.10+** ([installation guide](https://www.python.org/downloads/))
- **uv** ([installation guide](https://docs.astral.sh/uv/getting-started/installation/))
- **Alpaca Trading API keys** (free paper trading account)
- **MCP client** (Claude Desktop, Cursor, VS Code, etc.)

## Getting Your API Keys

1. Visit the [Alpaca Dashboard](https://app.alpaca.markets/paper/dashboard/overview)
2. Create a free paper trading account
3. Generate API keys from the dashboard

## Setup

Add the server to your MCP client config, then restart the client. No `init` command, no `.env` files — credentials are set in **one place only**.

### Claude Desktop

Edit `~/Library/Application Support/Claude/claude_desktop_config.json` (Mac) or `%APPDATA%\Claude\claude_desktop_config.json` (Windows):

```json
{
  "mcpServers": {
    "alpaca": {
      "command": "uvx",
      "args": ["alpaca-mcp-server"],
      "env": {
        "ALPACA_API_KEY": "your_alpaca_api_key",
        "ALPACA_SECRET_KEY": "your_alpaca_secret_key"
      }
    }
  }
}
```

### Claude Mobile

Claude Mobile requires a remote MCP server. This package does not configure remote MCP authentication, so do not expose it directly to the public internet with your Alpaca API keys. Use the local stdio setup from a supported desktop client.

### ChatGPT

ChatGPT requires a remote MCP server. This package does not configure remote MCP authentication, so do not expose it directly to the public internet with your Alpaca API keys. Use the local stdio setup from a supported desktop client.

### Cursor

Install from the [Cursor Directory](https://cursor.directory/mcp/alpaca) in a few clicks, or add to `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "alpaca": {
      "command": "uvx",
      "args": ["alpaca-mcp-server"],
      "env": {
        "ALPACA_API_KEY": "your_alpaca_api_key",
        "ALPACA_SECRET_KEY": "your_alpaca_secret_key"
      }
    }
  }
}
```

### VS Code

Create `.vscode/mcp.json` in your project root. See the [official docs](https://code.visualstudio.com/docs/copilot/chat/mcp-servers).

```json
{
  "servers": {
    "alpaca": {
      "type": "stdio",
      "command": "uvx",
      "args": ["alpaca-mcp-server"],
      "env": {
        "ALPACA_API_KEY": "your_alpaca_api_key",
        "ALPACA_SECRET_KEY": "your_alpaca_secret_key"
      }
    }
  }
}
```

### PyCharm

See the [official guide](https://www.jetbrains.com/help/ai-assistant/configure-an-mcp-server.html).

1. Go to File → Settings → Tools → Model Context Protocol (MCP)
2. Add a new server:
  - **Type**: stdio
  - **Command**: uvx
  - **Arguments**: alpaca-mcp-server
3. Set environment variables:
  ```
   ALPACA_API_KEY=your_alpaca_api_key
   ALPACA_SECRET_KEY=your_alpaca_secret_key
  ```

### Claude Code

```bash
claude mcp add alpaca --scope user --transport stdio uvx alpaca-mcp-server \
  --env ALPACA_API_KEY=your_alpaca_api_key \
  --env ALPACA_SECRET_KEY=your_alpaca_secret_key
```

Verify with `/mcp` in the Claude Code CLI.

### Antigravity CLI

See the [Antigravity MCP docs](https://antigravity.google/docs/mcp).

Add to `~/.gemini/antigravity-cli/mcp_config.json` (global) or `.agents/mcp_config.json` (workspace):

```json
{
  "mcpServers": {
    "alpaca": {
      "command": "uvx",
      "args": ["alpaca-mcp-server"],
      "env": {
        "ALPACA_API_KEY": "your_alpaca_api_key",
        "ALPACA_SECRET_KEY": "your_alpaca_secret_key"
      }
    }
  }
}
```

### Docker

```bash
git clone https://github.com/alpacahq/alpaca-mcp-server.git
cd alpaca-mcp-server
docker build -t mcp/alpaca:latest .
```

Add to your MCP client config:

```json
{
  "mcpServers": {
    "alpaca": {
      "command": "docker",
      "args": [
        "run", "--rm", "-i",
        "-e", "ALPACA_API_KEY=your_key",
        "-e", "ALPACA_SECRET_KEY=your_secret",
        "-e", "ALPACA_PAPER_TRADE=true",
        "mcp/alpaca:latest"
      ]
    }
  }
}
```

### Vercel

The Vercel entrypoint in `pyproject.toml` serves Streamable HTTP at `/mcp`. Add `ALPACA_API_KEY`, `ALPACA_SECRET_KEY`, and `MCP_AUTH_TOKEN` as Vercel environment variables. Set `MCP_AUTH_TOKEN` to a long, random secret; requests must include `Authorization: Bearer <MCP_AUTH_TOKEN>`. Point your MCP client to `https://<your-deployment>/mcp`. Keep paper trading enabled until you have verified the deployment.

## Configuration

Configuration is through environment variables set in your MCP client or deployment platform. No files are written to disk.


| Variable             | Required         | Default | Description                                |
| -------------------- | ---------------- | ------- | ------------------------------------------ |
| `ALPACA_API_KEY`     | Yes              | —       | Your Alpaca API key                        |
| `ALPACA_SECRET_KEY`  | Yes              | —       | Your Alpaca secret key                     |
| `ALPACA_PAPER_TRADE` | No               | `true`  | Set to `false` for live trading            |
| `ALPACA_TOOLSETS`    | No               | all     | Comma-separated list of toolsets to enable |
| `MCP_AUTH_TOKEN`     | Vercel deployment | —       | Bearer token required to access the Vercel endpoint |


### Switching to Live Trading

Update the `env` block in your MCP client config and restart:

```json
{
  "env": {
    "ALPACA_API_KEY": "your_live_api_key",
    "ALPACA_SECRET_KEY": "your_live_secret_key",
    "ALPACA_PAPER_TRADE": "false"
  }
}
```

### Toolset Filtering

By default, all tools are enabled. To limit the server to specific toolsets, set `ALPACA_TOOLSETS`:

```json
{
  "env": {
    "ALPACA_API_KEY": "...",
    "ALPACA_SECRET_KEY": "...",
    "ALPACA_TOOLSETS": "market-data,account"
  }
}
```

See the [Toolsets](#toolsets) section for available names.

### User-Agent

The `User-Agent` header defaults to `APCA-MCP-TRADING/<version>` to identify this server to Alpaca. Override it with `ALPACA_MCP_USER_AGENT` if needed.

### Custom Data API URL

By default, market data requests use `https://data.alpaca.markets`. For broker users, set `DATA_API_URL` to your data endpoint.

### ReadMe Docs MCP

Docs are scoped to the Trading API, Market Data API, and Authentication API specs; Broker API endpoint docs are intentionally excluded from this server.

If the ReadMe MCP lookup fails, tool responses include fallback links to Alpaca's public docs plus `llms.txt` and `llms-full.txt`.

## Features

- **Market Data** — Real-time quotes, trades, and price bars for stocks, crypto, and options. Historical data with flexible timeframes. Option Greeks and implied volatility.
- **Account Management** — View balances, buying power, account status, and portfolio history.
- **Order Management** — Place market, limit, stop, stop-limit, and trailing-stop orders for stocks, crypto, and options. Cancel orders individually or in bulk.
- **Options Trading** — Search contracts by expiration/strike/type. Place single-leg or multi-leg strategies. Get latest quotes, Greeks, and IV.
- **Crypto Trading** — Market, limit, and stop-limit orders with GTC/IOC. Quantity or notional-based.
- **Position Management** — View, close, or liquidate positions. Exercise option contracts.
- **News** — News articles filterable by ticker and date range.
- **Market Status** — Market open/close times, calendar, corporate actions.
- **Watchlists** — Create, update, and manage watchlists.
- **Asset Search** — Query details for stocks, ETFs, crypto, and options with filtering.

## Example Prompts

**Basic Trading**

1. What's my current account balance and buying power on Alpaca?
2. Show me my current positions in my Alpaca account.
3. Buy 5 shares of AAPL at market price.
4. Sell 5 shares of TSLA with a limit price of $300.
5. Cancel all open stock orders.
6. Cancel the order with ID abc123.
7. Liquidate my entire position in GOOGL.
8. Close 10% of my position in NVDA.
9. Place a limit order to buy 100 shares of MSFT at $450.
10. Place a market order to sell 25 shares of META.

**Crypto Trading**

1. Place a market order to buy 0.01 ETH/USD.
2. Place a limit order to sell 0.01 BTC/USD at $110,000.

**Option Trading**

1. Show me available option contracts for AAPL expiring next month.

2. Place a call debit spread on SPY, buying the $650 call and selling the $655 call next month.

**Market Data**

1. What's the latest price of NVDA?
2. Show me the top movers today.
3. Get the latest BTC/USD price.
4. Show me a 30-day daily chart for AAPL.

**Portfolio**

1. How has my portfolio performed this month?
2. What's my current exposure by asset class?
3. Show me my portfolio history over the last year.

## Available Tools

<details>
<summary>Account & Portfolio</summary>

* `get_account_info` — Retrieve account information including status, balances, and buying power
* `get_account_configurations` — Retrieve account trading configurations
* `get_account_activities` — Retrieve account activities (trades, deposits, dividends)
* `get_portfolio_history` — Retrieve historical portfolio performance
* `get_all_positions` — Retrieve all open positions
* `get_open_position` — Retrieve a specific open position
* `close_position` — Close a position or partially close a position
* `exercise_options_position` — Exercise an options position

</details>

<details>
<summary>Trading</summary>

* `place_order` — Submit a single or multi-leg order
* `cancel_order` — Cancel an open order
* `cancel_all_orders` — Cancel all open orders
* `get_order_by_id` — Retrieve an order by ID
* `get_orders` — Retrieve orders with filtering

</details>

<details>
<summary>Positions</summary>

* `get_all_positions` — Retrieve all open positions

</details>

<details>
<summary>Market Data</summary>

* `get_stock_bars` — Retrieve historical stock bars
* `get_stock_latest_quote` — Retrieve the latest stock quote
* `get_stock_latest_trade` — Retrieve the latest stock trade
* `get_crypto_bars` — Retrieve historical crypto bars
* `get_crypto_latest_quote` — Retrieve the latest crypto quote
* `get_crypto_latest_trade` — Retrieve the latest crypto trade

</details>

...