import asyncio

import app.mcp_server as m

tools = asyncio.run(m.mcp.list_tools())
names = sorted(t.name for t in tools)
print("Total MCP tools:", len(names))

expected = ["search_jobs_filtered", "check_expired_jobs", "list_stale_applications",
            "generate_followup_email", "create_github_repo"]
missing = [n for n in expected if n not in names]
assert not missing, "Missing tools: " + str(missing)
print("New tools registered OK:", expected)
