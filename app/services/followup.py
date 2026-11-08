import json
import os
import re
import smtplib
from datetime import datetime, timedelta
from email.message import EmailMessage

from app import config
from app.database import session_scope
from app.llm import generate_json
from app.models import Application, Job

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
KINDS = {
    "applied": "a polite follow-up on a job application sent several days ago that got no reply",
    "interview_thanks": "a short thank-you email after a job interview",
    "rejection_feedback": "a polite reply to a rejection that thanks them and asks for brief feedback",
}
REMINDED_PATH = config.DATA_DIR / "followup_reminded.json"
MAX_BODY_WORDS = 300


def recipient_from_notes(notes):
    """Email apply ke waqt jo address use hua tha (notes mein 'Email apply: addr')."""
    m = re.search(r"Email apply:\s*(" + EMAIL_RE.pattern + ")", notes or "")
    return m.group(1).lower() if m else ""


def select_due(rows, days, now=None):
    """rows: dicts (status, updated_at, notes). Wo jo Applied hain, `days` din purani, aur follow-up nahi hua."""
    cutoff = (now or datetime.utcnow()) - timedelta(days=days)
    due = [
        r for r in rows
        if r["status"] == "Applied" and r["updated_at"] and r["updated_at"] <= cutoff
        and "Follow-up sent" not in (r["notes"] or "")
    ]
    return sorted(due, key=lambda r: r["updated_at"])


def due_followups(days=7):
    with session_scope() as db:
        rows = (db.query(Application, Job).join(Job, Application.job_id == Job.id)
                .filter(Application.status == "Applied").all())
        data = [{"application_id": a.id, "title": j.title, "company": j.company,
                 "status": a.status, "updated_at": a.updated_at, "notes": a.notes or ""}
                for a, j in rows]
    now = datetime.utcnow()
    return [
        {
            "application_id": r["application_id"],
            "job": f"{r['title']} @ {r['company']}",
            "applied_on": r["updated_at"].strftime("%Y-%m-%d"),
            "days_ago": (now - r["updated_at"]).days,
            "recipient": recipient_from_notes(r["notes"]) or "(pata nahi, aap khud bhejoge)",
        }
        for r in select_due(data, days, now)
    ]


def remind_due(days=7):
    """Sirf wo due follow-ups jinki reminder pehle nahi gayi. Reminder yaad rakhta hai (nag nahi karta)."""
    try:
        seen = set(json.loads(REMINDED_PATH.read_text(encoding="utf-8")))
    except Exception:
        seen = set()
    fresh = [d for d in due_followups(days) if d["application_id"] not in seen]
    if fresh:
        seen.update(d["application_id"] for d in fresh)
        REMINDED_PATH.write_text(json.dumps(sorted(seen)), encoding="utf-8")
    return fresh


def _facts(application_id):
    with session_scope() as db:
        a = db.get(Application, application_id)
        if not a:
            raise ValueError(f"Application {application_id} nahi mili.")
        j = db.get(Job, a.job_id)
        when = a.applied_at or a.updated_at
        return {
            "notes": a.notes or "",
            "applied_on": when.strftime("%Y-%m-%d") if when else "unknown",
            "title": j.title,
            "company": j.company,
        }


def _candidate_name():
    try:
        from app.services.profile import load_profile

        name = (load_profile().get("full_name") or "").strip()
        if name:
            return name
    except Exception:
        pass
    try:
        from app.services.job_matcher import get_latest_resume

        for line in (get_latest_resume()["raw_text"] or "").splitlines():
            if line.strip():
                return line.strip()
    except Exception:
        pass
    return "Applicant"


def draft_followup(application_id, kind="applied"):
    """Follow-up email ka draft. Kuch bheja nahi jata."""
    if kind not in KINDS:
        raise ValueError(f"kind in mein se ho: {list(KINDS)}")
    f = _facts(application_id)
    name = _candidate_name()
    prompt = f"""
Write {KINDS[kind]}. Return JSON with exactly these keys: "subject", "body".

STRICT RULES:
- Use ONLY these facts: job title, company, application date, candidate name. Do not invent interview details, person names, dates, salary or promises.
- Start with "Dear Hiring Team,".
- 70-110 words. Polite, no pressure, no exaggeration. Plain text.
- End with "Sincerely," and then the candidate name.

FACTS: job title: {f["title"]}; company: {f["company"]}; application date: {f["applied_on"]}; candidate name: {name}.
"""
    data = generate_json(
        prompt,
        system_instruction="You write short, honest professional emails. Return only valid JSON.",
        temperature=0.4,
    )
    subject = str(data.get("subject", "")).strip() or f"Following up: {f['title']}"
    return {
        "application_id": application_id,
        "kind": kind,
        "to": recipient_from_notes(f["notes"]),
        "subject": subject[:200],
        "body": str(data.get("body", "")).strip(),
    }


def mark_followup_done(application_id, note="user ne khud bheja"):
    with session_scope() as db:
        a = db.get(Application, application_id)
        if not a:
            raise ValueError(f"Application {application_id} nahi mili.")
        line = f"Follow-up sent {datetime.utcnow().strftime('%Y-%m-%d')}: {note}"
        a.notes = f"{a.notes or ''}\n{line}".strip()
    return {"marked": True}


def send_followup(application_id, subject, body, to_email, dry_run=True):
    """Follow-up bhejta hai. Real send sirf usi address par jo apply ke waqt use hua tha."""
    to_email = (to_email or "").strip().lower()
    subject, body = (subject or "").strip(), (body or "").strip()
    if not EMAIL_RE.fullmatch(to_email):
        return {"error": "Email address sahi nahi hai."}
    if not subject or not body:
        return {"error": "Subject aur body dono chahiye."}
    if len(body.split()) > MAX_BODY_WORDS:
        return {"error": f"Body {MAX_BODY_WORDS} lafz se chhoti rakho."}

    f = _facts(application_id)
    stored = recipient_from_notes(f["notes"])
    preview = {"to": to_email, "subject": subject, "words": len(body.split()),
               "job": f"{f['title']} @ {f['company']}", "matches_apply_address": to_email == stored}
    if dry_run:
        return {"dry_run": True, **preview}

    if to_email != stored:
        return {"error": "Real send sirf usi address par hota hai jo apply ke waqt use hua tha. "
                         "Draft copy karke khud bhejo, phir mark_followup_done chalao."}
    if os.getenv("FOLLOWUP_SEND_ENABLED", "false").lower() != "true":
        return {"error": "Follow-up bhejna band hai. .env mein FOLLOWUP_SEND_ENABLED=true karo."}
    if not (os.getenv("SMTP_USER") and os.getenv("SMTP_PASSWORD")):
        return {"error": "SMTP_USER / SMTP_PASSWORD .env mein set nahi hain."}

    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, os.getenv("SMTP_USER"), to_email
    msg.set_content(body)
    try:
        with smtplib.SMTP_SSL(os.getenv("SMTP_HOST", "smtp.gmail.com"),
                              int(os.getenv("SMTP_PORT", "465"))) as server:
            server.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD"))
            server.send_message(msg)
    except Exception as e:
        return {"error": f"Email nahi gayi: {e}"}
    mark_followup_done(application_id, f"sent to {to_email}")
    return {"dry_run": False, "sent_to": to_email}
