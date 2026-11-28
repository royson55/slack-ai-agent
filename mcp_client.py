import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# How to start the server: run task_server.py with the same Python as this project
SERVER = StdioServerParameters(
    command=sys.executable,
    args=[str(Path(__file__).parent / "task_server.py")],
)


async def _list_tools():
    async with stdio_client(SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.list_tools()
            return result.tools


async def _call_tool(name, arguments):
    async with stdio_client(SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(name, arguments)
            text = "\n".join(c.text for c in result.content if hasattr(c, "text"))
            return f"Error: {text}" if result.is_error else text


# Simple (non-async) versions the agent can call directly
def list_mcp_tools():
    return asyncio.run(_list_tools())


def call_mcp_tool(name, arguments):
    return asyncio.run(_call_tool(name, arguments))


# ---------- Test ----------
if __name__ == "__main__":
    print("🔌 Connecting to the MCP server...\n")

    tools = list_mcp_tools()
    print(f"Found {len(tools)} tools:")
    for tool in tools:
        print(f"  • {tool.name}: {tool.description}")

    print("\n📝 Calling create_task...")
    print(call_mcp_tool("create_task", {"title": "Test the MCP connection", "owner": "me"}))

    print("\n📋 Calling list_tasks...")
    print(call_mcp_tool("list_tasks", {}))