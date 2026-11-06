import re

from app.database import session_scope
from app.models import Job, Application
from app.services._compat import g
from app.services.expiry import load_expired

PK_WORDS = ["pakistan", "karachi", "lahore", "islamabad", "rawalpindi", "hyderabad",
            "faisalabad", "peshawar", "multan", "sialkot", "quetta"]


def _blob(job):
    parts = [g(job, "title", default=""), g(job, "location", default=""),
             g(job, "description", default=""), g(job, "company", default=""),
             g(job, "site", default="")]
    return " ".join(str(p) for p in parts).lower()


def is_remote(job):
    b = _blob(job)
    return "remote" in b or "work from home" in b


def is_internship(job):
    b = _blob(job)
    return re.search(r"\bintern(ship)?s?\b", b) is not None or "trainee" in b


def is_international(job):
    loc = str(g(job, "location", default="")).lower()
    for w in ("remote", "anywhere", "worldwide", "hybrid", "onsite"):
        loc = loc.replace(w, " ")
    rest = re.sub(r"[^a-z]+", " ", loc).strip()
    if not rest:
        return False
    return not any(w in rest for w in PK_WORDS)


def filter_jobs(jobs, remote=None, onsite=None, internship=None,
                international=None, keyword="", min_score=None):
    out = []
    kw = (keyword or "").lower().strip()
    for j in jobs:
        if remote is True and not is_remote(j):
            continue
        if onsite is True and is_remote(j):
            continue
        if internship is True and not is_internship(j):
            continue
        if internship is False and is_internship(j):
            continue
        if international is True and not is_international(j):
            continue
        if international is False and is_international(j):
            continue
        if kw and kw not in _blob(j):
            continue
        if min_score is not None:
            if (g(j, "match_score", default=0) or 0) < min_score:
                continue
        out.append(j)
    return out


def search(remote=None, onsite=None, internship=None, international=None,
           keyword="", min_score=None, limit=20, include_expired=False):
    expired = load_expired()
    with session_scope() as s:
        rows = s.query(Job).all()
        statuses = {}
        for a in s.query(Application).all():
            statuses[a.job_id] = a.status
        rows = filter_jobs(rows, remote, onsite, internship, international, keyword, min_score)
        if not include_expired:
            rows = [j for j in rows if j.id not in expired]
        rows.sort(key=lambda j: j.match_score or 0, reverse=True)
        res = []
        for j in rows[:limit]:
            res.append({
                "id": j.id, "title": j.title, "company": j.company,
                "location": j.location, "site": j.site,
                "score": j.match_score, "application_status": statuses.get(j.id, "Not applied"),
                "url": j.job_url, "remote": is_remote(j),
                "internship": is_internship(j), "international": is_international(j),
                "expired": j.id in expired,
            })
        return res
