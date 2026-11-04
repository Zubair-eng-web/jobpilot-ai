import asyncio

from app.mcp_server import mcp


async def main():
    tools = await mcp.list_tools()
    print("Tools:", len(tools))
    for t in tools:
        print("-", t.name)

    result = await mcp.call_tool("get_summary", {})
    print("\nget_summary:", result)

    result = await mcp.call_tool("run_auto_apply", {"dry_run": True, "min_score": 0})
    print("\nDry run (kuch bheja nahi jata):", result)


asyncio.run(main())
