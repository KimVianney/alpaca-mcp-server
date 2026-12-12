"""Vercel entry point: exposes the hosted ASGI app as ``app``."""

import os
import sys
from pathlib import Path

try:
    import alpaca_mcp_server  # noqa: F401
except ModuleNotFoundError:
    # The project was not installed as a package; import it from the src layout.
    sys.path.insert(0, str(Path(__file__).parent / "src"))
    # Without installed package metadata the default User-Agent cannot be derived.
    os.environ.setdefault("ALPACA_MCP_USER_AGENT", "APCA-MCP-TRADING")

from alpaca_mcp_server.hosted import create_app  # noqa: E402

app = create_app()
