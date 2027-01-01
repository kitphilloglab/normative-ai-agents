"""Day 14: MCP v1 SDK stdio example; only synthetic, read-only retrieval."""
import asyncio
import sys



def search_policy(query: str) -> str:
    from .retrieval import context_json

    return context_json(query)


def serve() -> None:
    from mcp.server.fastmcp import FastMCP

    server = FastMCP("logickit-policy-demo")
    server.tool()(search_policy)
    server.run(transport="stdio")


async def demo_client() -> None:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(command=sys.executable,
                                   args=["-m", "normative_ai.mcp_demo", "serve"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print([t.name for t in tools.tools])
            result = await session.call_tool("search_policy", {"query": "customer identifiers"})
            if result.isError:
                raise RuntimeError("MCP tool failed")
            print(result.content)


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "serve":
        serve()
    else:
        asyncio.run(demo_client())
