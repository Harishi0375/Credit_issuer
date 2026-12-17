"""MCP client: connects to every MCP server listed below and returns their tools as LangChain tools."""
import asyncio

from langchain_mcp_adapters.client import MultiServerMCPClient

# Dictionary of MCP servers: one entry per server file, saying how to start it.
# Each server reports its own tools after the client connects.
SERVERS = {
    "market": {"command": "python", "args": ["-m", "src.mcp_server.mcp_server"],
               "transport": "stdio"},
}


async def get_mcp_tools():
    """Start every server in SERVERS and return all their tools as LangChain tools."""
    client = MultiServerMCPClient(SERVERS)
    return await client.get_tools()


async def _check():
    tools = await get_mcp_tools()
    for t in tools:
        print(f"{t.name}: {t.description[:80]}")
    analytics = next(t for t in tools if t.name == "bond_analytics")
    print(await analytics.ainvoke({"bond_id": "BAS-2032-DEMO"}))


if __name__ == "__main__":
    asyncio.run(_check())