"""CLAUDE.md: every capability is an MCP tool and docs/mcp/MCP_TOOL_CATALOG.md is the contract. Every tool the
server registers must appear in the catalog, by its own name or its dotted catalog name (fleet_get -> fleet.get)."""
import asyncio
from pathlib import Path

from jailbird_server import mcp_server


def test_every_tool_is_in_the_catalog():
    cat = (Path(__file__).resolve().parents[2] / "docs/mcp/MCP_TOOL_CATALOG.md").read_text()
    names = [t.name for t in asyncio.run(mcp_server.mcp.list_tools())]
    missing = [n for n in names if n not in cat and n.replace("_", ".", 1) not in cat]
    assert not missing, f"add these to docs/mcp/MCP_TOOL_CATALOG.md: {missing}"
    assert len(names) >= 88
