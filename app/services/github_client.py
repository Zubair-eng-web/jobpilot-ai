import os

import requests

from app import config  # .env load

API = "https://api.github.com"


def _headers():
    h = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "JobPilot-FYP",
    }
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def api_get(path, params=None):
    r = requests.get(f"{API}{path}", headers=_headers(), params=params, timeout=20)
    if r.status_code == 403 and r.headers.get("X-RateLimit-Remaining") == "0":
        raise RuntimeError("GitHub rate limit khatam. Thori der baad try karo.")
    r.raise_for_status()
    return r.json()


def whoami():
    return api_get("/user")["login"]


def rate_limit():
    res = api_get("/rate_limit")["resources"]
    return {"core": res["core"]["remaining"], "search": res["search"]["remaining"]}


def search_repos(query, sort="stars", limit=5):
    data = api_get(
        "/search/repositories",
        {"q": query, "sort": sort, "order": "desc", "per_page": limit},
    )
    return [
        {
            "name": i["full_name"],
            "stars": i["stargazers_count"],
            "url": i["html_url"],
            "description": i.get("description") or "",
        }
        for i in data["items"]
    ]
