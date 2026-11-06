import os
import json
from datetime import datetime

from app.database import session_scope
from app.llm import generate_text
from app.models import Job, Application

RULES = (
    "Write a short, polite follow-up email (80-120 words) for a job application.\n"
    "Rules: use ONLY the facts given below. Do not invent skills, experience, dates or "
    "interview details. Do not exaggerate. Do not use words like extensive or proficient. "
    "Ask politely about the status of the application. "
    "The first line must be 'Subject: ...'. End with the candidate name given below.\n"
)


def _days_since(dt):
    if not dt:
        return None
    try:
        if isinstance(dt, str):
            dt = datetime.fromisoformat(dt)
        return (datetime.utcnow() - dt.replace(tzinfo=None)).days
    except Exception:
        return None


def candidate_name():
    try:
        with open("data/profile.json", encoding="utf-8") as f:
            p = json.load(f)
        for k in ("full_name", "name", "Full Name", "Name"):
            if isinstance(p, dict) and p.get(k):
                return str(p[k])
    except Exception:
        pass
    return os.getenv("CANDIDATE_NAME", "Candidate")


def find_stale(days=7):
    out = []
    with session_scope() as s:
        for a in s.query(Application).all():
            if "applied" not in str(a.status or "").lower():
                continue
            d = _days_since(a.applied_at or a.updated_at)
            if d is None or d < days:
                continue
            j = s.query(Job).filter(Job.id == a.job_id).first()
            out.append({"job_id": a.job_id, "title": j.title if j else "",
                        "company": j.company if j else "", "days": d,
                        "status": a.status})
    return out


def build_prompt(title, company, days, name):
    return (RULES + "Job title: " + str(title) + "\nCompany: " + str(company) +
            "\nDays since applied: " + str(days) + "\nCandidate name: " + str(name) + "\n")


def generate_followup(job_id, name=None):
    name = name or candidate_name()
    with session_scope() as s:
        j = s.query(Job).filter(Job.id == job_id).first()
        if j is None:
            return {"error": "Job " + str(job_id) + " not found"}
        a = s.query(Application).filter(Application.job_id == job_id).first()
        days = _days_since((a.applied_at or a.updated_at) if a else None) or 0
        prompt = build_prompt(j.title, j.company, days, name)
    text = str(generate_text(prompt, temperature=0.4)).strip()
    subject, body = "", text
    if text.lower().startswith("subject:"):
        first, _, rest = text.partition("\n")
        subject = first.split(":", 1)[1].strip()
        body = rest.strip()
    return {"job_id": job_id, "subject": subject, "body": body, "sent": False}
