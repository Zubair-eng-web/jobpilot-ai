import imaplib
import os
import smtplib
import time
from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text

from app import config
from app.api import auth
from app.database import engine, session_scope
from app.models import Application, Job

router = APIRouter(prefix="/api", dependencies=[Depends(auth.require_user)])
COOLDOWN = 30
_last = {}
NAMES = ("smtp", "imap", "gemini", "github")


def _sec(name):
    try:
        from app.services.secrets_store import get_secret

        v = get_secret(name)
        if v:
            return v
    except Exception:
        pass
    return os.getenv(name) or ""


def _flag(name):
    v = getattr(config, name, None)
    if v is None:
        v = os.getenv(name, "false").strip().lower() == "true"
    return bool(v)


def _db_check():
    try:
        with engine.connect() as c:
            c.execute(text("SELECT 1"))
        return True, "Database reachable"
    except Exception as e:
        return False, "Database error: " + str(e)[:100]


@router.get("/integrations")
def integrations():
    ok, msg = _db_check()
    cfg = {
        "smtp": bool(_sec("SMTP_USER") and _sec("SMTP_PASSWORD")),
        "imap": bool(_sec("IMAP_HOST") and _sec("IMAP_USER") and _sec("IMAP_PASSWORD")),
        "gemini": bool(_sec("GEMINI_API_KEY")),
        "github": bool(_sec("GITHUB_TOKEN")),
    }
    return {"database": {"ok": ok, "message": msg}, "configured": cfg}


def _test_smtp():
    host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("SMTP_PORT", "465"))
    if port == 465:
        s = smtplib.SMTP_SSL(host, port, timeout=12)
    else:
        s = smtplib.SMTP(host, port, timeout=12)
        s.starttls()
    try:
        s.login(_sec("SMTP_USER"), _sec("SMTP_PASSWORD"))
    finally:
        try:
            s.quit()
        except Exception:
            pass
    return "SMTP login worked (no email was sent)"


def _test_imap():
    m = imaplib.IMAP4_SSL(_sec("IMAP_HOST"), timeout=12)
    try:
        m.login(_sec("IMAP_USER"), _sec("IMAP_PASSWORD"))
    finally:
        try:
            m.logout()
        except Exception:
            pass
    return "IMAP login worked (no mail was read)"


def _test_gemini():
    from app.llm import generate_text

    r = generate_text("Reply with the single word OK", temperature=0, retries=1)
    if not r:
        raise RuntimeError("Empty answer from Gemini")
    return "Gemini answered"


def _test_github():
    from app.services.github_client import whoami

    r = whoami()
    if not r or (isinstance(r, dict) and r.get("error")):
        raise RuntimeError("GitHub did not accept the token")
    return "GitHub API accepted the token"


TESTS = {"smtp": _test_smtp, "imap": _test_imap, "gemini": _test_gemini, "github": _test_github}


@router.post("/integrations/test/{name}")
def test_integration(name: str):
    if name not in TESTS:
        raise HTTPException(404, "Unknown integration")
    now = time.time()
    if now - _last.get(name, 0) < COOLDOWN:
        raise HTTPException(429, "Wait a few seconds before testing again")
    _last[name] = now
    try:
        return {"ok": True, "message": TESTS[name]()}
    except Exception as e:
        return {"ok": False, "message": (type(e).__name__ + ": " + str(e))[:160]}


SCHEDULE = [
    ("Expiry scan", "EXPIRY_HOUR", "06:30"),
    ("Job search", "SEARCH_HOUR", "07:00"),
    ("Alert emails", "ALERT_HOUR", "07:30"),
    ("Daily report", "REPORT_HOUR", "08:00"),
    ("GitHub digest", "GITHUB_DIGEST_HOUR", "09:00"),
    ("Follow-up reminder", "FOLLOWUP_HOUR", "Monday 10:00"),
    ("Inbox check", "", "every 30 minutes"),
]


def _runs():
    try:
        with engine.connect() as c:
            rows = c.execute(text("SELECT job_id, last_run, seconds, status FROM scheduler_runs")).mappings().all()
        return {r["job_id"]: {"last_run": r["last_run"], "seconds": r["seconds"], "status": r["status"]} for r in rows}
    except Exception:
        return {}


@router.get("/automation")
def automation():
    return {
        "flags": {n: _flag(n) for n in
                  ("AUTO_APPLY_ENABLED", "EMAIL_APPLY_ENABLED", "AUTOPILOT_ENABLED", "FOLLOWUP_SEND_ENABLED")},
        "limits": {n: getattr(config, n, None) for n in
                   ("MATCH_THRESHOLD", "MAX_APPLICATIONS_PER_DAY")},
        "schedule": [{"name": n, "default": d, "env": e, "env_value": (os.getenv(e) if e else None)}
                     for n, e, d in SCHEDULE],
        "scheduler_runs": _runs(),
    }


@router.get("/analytics")
def analytics():
    with session_scope() as s:
        jobs = s.query(Job.site, Job.match_score).all()
        apps = s.query(Application.status, Application.applied_at, Application.updated_at).all()
    buckets = Counter()
    for _, sc in jobs:
        if sc is None:
            buckets["Unscored"] += 1
        elif sc >= 80:
            buckets["80-100"] += 1
        elif sc >= 60:
            buckets["60-79"] += 1
        elif sc >= 40:
            buckets["40-59"] += 1
        else:
            buckets["0-39"] += 1
    order = ["0-39", "40-59", "60-79", "80-100", "Unscored"]
    sites = Counter((site or "Unknown") for site, _ in jobs)
    status = Counter((st or "Unknown") for st, _, _ in apps)
    today = datetime.now(timezone.utc).date()
    days = [(today - timedelta(days=i)) for i in range(13, -1, -1)]
    per_day = Counter()
    for _, applied, updated in apps:
        d = applied or updated
        if d:
            per_day[d.date()] += 1
    return {
        "totals": {"jobs": len(jobs), "applications": len(apps)},
        "score_buckets": [{"name": k, "count": buckets.get(k, 0)} for k in order],
        "sites": [{"name": k, "count": v} for k, v in sites.most_common(8)],
        "status": [{"name": k, "count": v} for k, v in status.most_common()],
        "per_day": [{"name": d.strftime("%d %b"), "count": per_day.get(d, 0)} for d in days],
    }
