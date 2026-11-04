import asyncio
import html
import os
import re
import secrets
from urllib.parse import parse_qs

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, PlainTextResponse

from app import config
from app.database import init_db, session_scope
from app.models import Job
from app.services import job_matcher, notifications
from app.services.job_search import save_jobs

app = FastAPI()
URL_RE = re.compile(r"^https?://[^\s<>]+\.[^\s<>]+$")


def _page(title, lines):
    body = "".join(f"<p>{html.escape(l)}</p>" for l in lines)
    return HTMLResponse(
        "<meta charset='utf-8'><body style='font-family:sans-serif;max-width:560px;"
        f"margin:40px auto'><h3>{html.escape(title)}</h3>{body}"
        "<p style='color:#888'>Ye tab band kar sakte ho.</p></body>"
    )


def process_clip(f):
    """Job save + score. Return (title, lines)."""
    title = (f.get("title") or "").strip()[:300]
    company = (f.get("company") or "").strip()[:300] or "Unknown"
    url = (f.get("url") or "").strip()[:1000]
    desc = (f.get("description") or "").strip()[:8000]

    if not title or not URL_RE.match(url):
        return "Job save nahi hui", ["Title ya URL sahi nahi."]

    if any(b in url for b in ("smartapply.indeed.com", "accounts.google.com", "127.0.0.1", "localhost")):
        return "Ye job page nahi hai", ["Ye login ya apply ka page lagta hai. Asli job ka page kholo."]

    with session_scope() as db:
        row = db.query(Job).filter(Job.job_url == url).first()
        existing_id = row.id if row else None

    if existing_id:
        job_id, note = existing_id, "Ye job pehle se saved thi."
    else:
        saved = save_jobs(
            [
                {
                    "title": title,
                    "company": company,
                    "location": "",
                    "site": "clip",
                    "job_url": url,
                    "description": desc,
                }
            ]
        )
        job_id, note = saved[0]["id"], "Nayi job save ho gayi."

    lines = [f"{title} @ {company}", note]
    if len(desc) < 400:
        lines.append("Dhyan: description chhoti hai, score par bharosa kam hai.")

    try:
        resume = job_matcher.get_latest_resume()
        with session_scope() as db:
            j = db.get(Job, job_id)
            job = {"title": j.title, "company": j.company, "description": j.description}
        detail = job_matcher.match_job(resume, job)
        with session_scope() as db:
            j = db.get(Job, job_id)
            j.match_score = detail["match_score"]
            j.match_details = detail
        score = detail["match_score"]
        lines.append(f"Match score: {score:.0f}%")
        lines.append(f"Wajah: {detail.get('reason', '')}")
        if score >= config.MATCH_THRESHOLD:
            lines.append(f"Ye {config.MATCH_THRESHOLD}% se upar hai. Email bhej di.")
            notifications.notify(
                "new_jobs",
                f"Matching job ({score:.0f}%): {title} @ {company}",
                f"{url}\n{detail.get('reason', '')}",
                send_email=True,
            )
    except Exception as e:
        lines.append(
            f"Score abhi nahi nikla ({str(e)[:80]}). "
            "Baad mein 'match_jobs' chalane par nikal jayega."
        )

    lines.append(f"Job id: {job_id}")
    return "Job save ho gayi", lines


@app.get("/ping")
def ping():
    return PlainTextResponse("ok")


@app.post("/add")
async def add(request: Request):
    raw = (await request.body()).decode("utf-8", errors="ignore")
    f = {k: v[0] for k, v in parse_qs(raw).items()}
    token = os.getenv("CLIP_TOKEN", "")
    if not token or not secrets.compare_digest(f.get("token", ""), token):
        return PlainTextResponse("Forbidden", status_code=403)
    title, lines = await asyncio.to_thread(process_clip, f)
    return _page(title, lines)


if __name__ == "__main__":
    init_db()
    if not os.getenv("CLIP_TOKEN"):
        raise SystemExit(".env mein CLIP_TOKEN set karo")
    port = int(os.getenv("CLIP_PORT", "8765"))
    print(f"[clip] http://127.0.0.1:{port} par chal raha hai. Band karne ke liye Ctrl+C.")
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
