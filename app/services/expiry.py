import json
import os
import time
from urllib.parse import urlparse

import requests

from app.database import session_scope
from app.models import Job, Application

EXPIRED_FILE = os.path.join("data", "expired_jobs.json")

SKIP_HOSTS = ("linkedin.com", "indeed.com", "glassdoor.com", "rozee.pk",
              "mustakbil.com", "wellfound.com", "remotive.com")

EXPIRED_PHRASES = [
    "no longer available", "no longer accepting", "position has been filled",
    "job has expired", "this job is closed", "job is no longer",
    "posting has expired", "vacancy has been filled", "this position is closed",
    "page not found", "job not found",
]

PROTECTED = ("applied", "interview", "rejected", "selected")


def load_expired():
    try:
        with open(EXPIRED_FILE, encoding="utf-8") as f:
            return set(int(x) for x in json.load(f))
    except Exception:
        return set()


def save_expired(ids):
    os.makedirs("data", exist_ok=True)
    with open(EXPIRED_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(ids), f)


def check_url(url, timeout=12):
    if not url or not str(url).startswith("http"):
        return "unknown", "invalid url"
    host = urlparse(url).netloc.lower()
    if any(h in host for h in SKIP_HOSTS):
        return "unknown", "platform skipped (terms of service)"
    try:
        r = requests.get(url, timeout=timeout, allow_redirects=True,
                         headers={"User-Agent": "JobPilot-AI link checker"})
    except requests.RequestException as e:
        return "unknown", str(e)[:80]
    if r.status_code in (404, 410):
        return "expired", "HTTP " + str(r.status_code)
    if r.status_code >= 400:
        return "unknown", "HTTP " + str(r.status_code)
    text = r.text[:200000].lower()
    for p in EXPIRED_PHRASES:
        if p in text:
            return "expired", p
    return "active", "ok"


def scan_jobs(limit=30, mark=True, delay=1.0):
    results = []
    expired = load_expired()
    with session_scope() as s:
        protected_ids = set()
        for a in s.query(Application).all():
            if any(p in str(a.status or "").lower() for p in PROTECTED):
                protected_ids.add(a.job_id)
        rows = s.query(Job).all()
        checked = 0
        for j in rows:
            if checked >= limit:
                break
            if j.id in protected_ids:
                continue
            state, reason = check_url(j.job_url)
            if reason.startswith("platform skipped") or reason == "invalid url":
                continue
            checked += 1
            results.append({"id": j.id, "title": j.title, "company": j.company,
                            "state": state, "reason": reason})
            if state == "expired":
                expired.add(j.id)
            elif state == "active":
                expired.discard(j.id)
            time.sleep(delay)
    if mark:
        save_expired(expired)
    return results


# ---- DB-backed storage (added) ----
from sqlalchemy import text as _text

from app.database import engine as _engine

_file_load = load_expired
_file_save = save_expired
_tbl = {"ok": False}


def _ensure_tbl():
    if _tbl["ok"]:
        return
    with _engine.begin() as c:
        c.execute(_text("CREATE TABLE IF NOT EXISTS expired_jobs (job_id INTEGER PRIMARY KEY)"))
        n = c.execute(_text("SELECT COUNT(*) FROM expired_jobs")).scalar()
        if not n:
            old_ids = _file_load()
            for i in old_ids:
                c.execute(_text("INSERT INTO expired_jobs (job_id) VALUES (:i)"), {"i": int(i)})
            if old_ids:
                _file_save(set())
    _tbl["ok"] = True


def load_expired():
    try:
        _ensure_tbl()
        with _engine.connect() as c:
            rows = c.execute(_text("SELECT job_id FROM expired_jobs")).fetchall()
        return set(int(r[0]) for r in rows)
    except Exception:
        return _file_load()


def save_expired(ids):
    try:
        _ensure_tbl()
        with _engine.begin() as c:
            c.execute(_text("DELETE FROM expired_jobs"))
            for i in ids:
                c.execute(_text("INSERT INTO expired_jobs (job_id) VALUES (:i)"), {"i": int(i)})
    except Exception:
        _file_save(ids)
