import json
import time

from app import config
from app.services import notifications
from app.services.github_discovery import AI_TOPICS, _search, _since, discover_ai_repos
from app.services.github_summary import summarize_repo

SEEN_PATH = config.DATA_DIR / "github_seen.json"


def _load_seen():
    try:
        return list(json.loads(SEEN_PATH.read_text(encoding="utf-8")))
    except Exception:
        return []


def _save_seen(seen):
    SEEN_PATH.write_text(json.dumps(seen[-2000:], indent=2), encoding="utf-8")


def trending_ai(days=7, per_topic=3, min_stars=20):
    """Pichhle `days` mein bani nayi AI repos, stars ke hisaab se."""
    found = {}
    for topic in AI_TOPICS:
        q = f"topic:{topic} created:>{_since(days)} stars:>{min_stars} fork:false archived:false"
        try:
            for r in _search(q, per_topic):
                r["topic"] = topic
                found.setdefault(r["name"], r)
        except Exception as e:
            print(f"[github] {topic} skip: {str(e)[:80]}")
    return sorted(found.values(), key=lambda r: r["stars"], reverse=True)


def build_digest(max_repos=5, summaries=3):
    seen = set(_load_seen())
    candidates = trending_ai() + discover_ai_repos(days=30, per_topic=2)

    fresh, names = [], set()
    for r in candidates:
        if r["name"] in seen or r["name"] in names:
            continue
        names.add(r["name"])
        fresh.append(r)
    fresh = fresh[:max_repos]

    lines = [f"Aaj ki {len(fresh)} nayi AI repos:", ""]
    for i, r in enumerate(fresh):
        lines.append(f"{i + 1}. {r['name']} | {r['stars']} stars | {r['language'] or 'n/a'}")
        lines.append(f"   {r['url']}")
        summary = None
        if i < summaries:
            try:
                summary = summarize_repo(r["name"])
                time.sleep(4.5)  # free tier: 15 requests/minute
            except Exception as e:
                print(f"[github] summary skip {r['name']}: {str(e)[:80]}")
        if summary:
            lines.append(f"   Kya hai: {summary.get('purpose', '')}")
            if summary.get("caution"):
                lines.append(f"   Dhyan: {summary['caution']}")
        elif r["description"]:
            lines.append(f"   {r['description'][:160]}")
        lines.append("")

    lines.append("Stars aur links GitHub se hain, summary Gemini ki hai.")
    lines.append("Kisi repo ka code chalane se pehle khud dekh lo.")
    return {"count": len(fresh), "text": "\n".join(lines), "names": [r["name"] for r in fresh]}


def send_digest(dry_run=False, **kw):
    d = build_digest(**kw)
    if d["count"] == 0:
        return {"sent": False, "count": 0, "reason": "koi nayi repo nahi"}
    if dry_run:
        return {"sent": False, "count": d["count"], "text": d["text"]}
    notifications.notify("info", f"GitHub: {d['count']} nayi AI repos", d["text"], send_email=True)
    _save_seen(_load_seen() + d["names"])
    return {"sent": True, "count": d["count"], "repos": d["names"]}
