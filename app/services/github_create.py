import os
import re

import requests

NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,100}$")


def _token():
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except Exception:
        pass
    return os.getenv("GITHUB_TOKEN", "")


def create_private_repo(name, description="", confirm=False):
    name = (name or "").strip()
    if not NAME_RE.match(name):
        return {"ok": False, "error": "Invalid repo name. Use letters, numbers, dot, dash, underscore only."}
    preview = {"name": name, "description": description, "private": True}
    if not confirm:
        return {"ok": True, "created": False, "preview": preview,
                "message": "Preview only. Call again with confirm=True to create this PRIVATE repo."}
    token = _token()
    if not token:
        return {"ok": False, "error": "GITHUB_TOKEN missing in .env"}
    try:
        r = requests.post(
            "https://api.github.com/user/repos",
            headers={"Authorization": "Bearer " + token,
                     "Accept": "application/vnd.github+json"},
            json={"name": name, "description": description[:300],
                  "private": True, "auto_init": False},
            timeout=20,
        )
    except requests.RequestException as e:
        return {"ok": False, "error": str(e)[:120]}
    if r.status_code == 201:
        d = r.json()
        return {"ok": True, "created": True, "url": d.get("html_url"), "private": d.get("private")}
    if r.status_code == 422:
        return {"ok": False, "error": "Repo already exists or name not allowed"}
    if r.status_code in (401, 403):
        return {"ok": False, "error": "Token rejected (needs repo permission)"}
    return {"ok": False, "error": "GitHub HTTP " + str(r.status_code)}
