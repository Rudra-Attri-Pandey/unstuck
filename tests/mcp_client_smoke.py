"""Verify interoperability with the optional MCP Python client SDK in CI."""

import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main() -> None:
    """Initialize a client and invoke each advertised guard."""
    params = StdioServerParameters(command=sys.executable, args=["-m", "unstuck.mcp_server"])
    async with stdio_client(params) as streams, ClientSession(*streams) as client:
        await client.initialize()
        tools = await client.list_tools()
        cases = {
            "retry_delay": ({"attempt": 0, "retry_after": 3}, 3),
            "memory_add": ({"role": "user", "content": "hello"}, [{"role": "user", "content": "hello"}]),
            "loop_action": ({"tool": "read"}, "ok"),
            "checkpoint": ({"operation": "save", "text": "hello"}, "saved"),
        }
        assert {tool.name for tool in tools.tools} == set(cases)
        for name, (arguments, expected) in cases.items():
            response = await client.call_tool(name, arguments)
            assert not response.isError
            assert json.loads(response.content[0].text) == expected


if __name__ == "__main__":
    asyncio.run(main())
