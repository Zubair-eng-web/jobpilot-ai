from app.services import github_client as g

try:
    print("Login:", g.whoami())
except Exception as e:
    print("Login fail:", str(e)[:100])

print("Rate limit:", g.rate_limit())
for r in g.search_repos("topic:mcp-server", limit=3):
    print("-", r["name"], "|", r["stars"], "stars |", r["url"])
