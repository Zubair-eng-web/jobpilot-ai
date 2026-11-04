from datetime import datetime, timedelta

from app.services.github_client import api_get

AI_TOPICS = ["agentic-ai", "mcp-server", "llm", "generative-ai", "ai-agents", "automation"]


def _search(query, limit):
    data = api_get(
        "/search/repositories",
        {"q": query, "sort": "stars", "order": "desc", "per_page": limit},
    )
    return [
        {
            "name": i["full_name"],
            "stars": i["stargazers_count"],
            "language": i.get("language") or "",
            "url": i["html_url"],
            "description": i.get("description") or "",
            "created": i["created_at"][:10],
            "pushed": i["pushed_at"][:10],
            "topic": "",
        }
        for i in data["items"]
    ]


def _since(days):
    return (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")


def trending(days=7, language=None, limit=10):
    """Pichhle `days` mein bani nayi repos, stars ke hisaab se (trending ka andaza)."""
    q = f"created:>{_since(days)} stars:>20 fork:false archived:false"
    if language:
        q += f" language:{language}"
    return _search(q, limit)


def discover_ai_repos(days=30, per_topic=3, topics=None):
    """AI topics ki taza aur mashhoor repos. Duplicates hata kar stars se sorted."""
    found = {}
    for topic in topics or AI_TOPICS:
        q = f"topic:{topic} pushed:>{_since(days)} fork:false archived:false"
        try:
            for r in _search(q, per_topic):
                r["topic"] = topic
                found.setdefault(r["name"], r)
        except Exception as e:
            print(f"[github] {topic} skip: {str(e)[:80]}")
    return sorted(found.values(), key=lambda r: r["stars"], reverse=True)
