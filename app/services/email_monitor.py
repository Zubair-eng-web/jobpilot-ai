import email
import imaplib
import os
import time
from email.header import decode_header

from app import config  # .env load karne ke liye
from app.database import session_scope
from app.llm import generate_json
from app.models import Application, Job
from app.services import notifications, tracker

PROCESSED_FILE = config.DATA_DIR / "processed_emails.txt"


def _load_processed():
    if PROCESSED_FILE.exists():
        return set(PROCESSED_FILE.read_text().split("\n"))
    return set()


def _mark_processed(message_id):
    with open(PROCESSED_FILE, "a") as f:
        f.write(message_id + "\n")


STATUS_MAP = {
    "confirmation": None,       # status wahi rehta hai, sirf note
    "interview": "Interview",
    "rejection": "Rejected",
    "selection": "Selected",
}


def _decode(value):
    parts = decode_header(value or "")
    out = ""
    for text, enc in parts:
        out += text.decode(enc or "utf-8", errors="ignore") if isinstance(text, bytes) else text
    return out


def _body(msg):
    """Email ka plain text nikalta hai."""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    return payload.decode(errors="ignore")
        return ""
    payload = msg.get_payload(decode=True)
    return payload.decode(errors="ignore") if payload else ""


def fetch_unread_emails(limit=20, since_days=7):
    """Pichhle kuch din ki unread emails laata hai."""
    host = os.getenv("IMAP_HOST")
    user = os.getenv("IMAP_USER")
    password = os.getenv("IMAP_PASSWORD")
    if not (host and user and password):
        raise ValueError(".env mein IMAP_HOST, IMAP_USER, IMAP_PASSWORD set karo")

    from datetime import datetime, timedelta

    since = (datetime.now() - timedelta(days=since_days)).strftime("%d-%b-%Y")
    emails = []

    with imaplib.IMAP4_SSL(host) as mail:
        mail.login(user, password)
        mail.select("INBOX", readonly=True)  # readonly: emails "read" mark nahi hongi
        _, data = mail.search(None, f'(UNSEEN SINCE "{since}")')
        ids = data[0].split()[-limit:]
        for i in ids:
            _, msg_data = mail.fetch(i, "(RFC822)")
            msg = email.message_from_bytes(msg_data[0][1])
            emails.append(
                {
                    "message_id": msg.get("Message-ID", ""),
                    "sender": _decode(msg.get("From")),
                    "subject": _decode(msg.get("Subject")),
                    "body": _body(msg)[:1500],
                }
            )
    return emails


def classify_email(mail):
    """Gemini se email ki type aur company ka naam nikalta hai."""
    prompt = f"""
Classify this email and return JSON with exactly these keys:
- "type": "confirmation" | "interview" | "rejection" | "selection" | "other"
- "company": company name the email is from or about (string, "" if unknown)
- "job_title": job title mentioned (string, "" if unknown)
- "summary": one short sentence

"confirmation" = application received. "selection" = job offer. Anything not about a job application is "other".

From: {mail["sender"]}
Subject: {mail["subject"]}
Body:
{mail["body"]}
"""
    return generate_json(
        prompt,
        system_instruction="You classify job-related emails. Return only valid JSON.",
    )


def _find_application(company):
    """Company ke naam se sabse naya matching application dhoondta hai."""
    if not company:
        return None
    with session_scope() as db:
        row = (
            db.query(Application, Job)
            .join(Job, Application.job_id == Job.id)
            .filter(Job.company.ilike(f"%{company}%"))
            .order_by(Application.id.desc())
            .first()
        )
        if not row:
            return None
        a, j = row
        return {"application_id": a.id, "title": j.title, "company": j.company}


def check_emails(limit=20, since_days=7):
    """Agent aur scheduler isi ko call karenge. Report return karta hai."""
    report = []
    processed = _load_processed()
    for mail in fetch_unread_emails(limit, since_days):
        mid = mail.get("message_id", "")
        if mid and mid in processed:
            continue
        try:
            info = classify_email(mail)
        except Exception as e:
            print(f"[email_monitor] classify skip: {e}")
            continue
        if mid:
            _mark_processed(mid)
        time.sleep(4.5)  # free tier: 15 requests/minute

        kind = info.get("type", "other")
        if kind not in STATUS_MAP:
            continue

        app = _find_application(info.get("company", ""))
        entry = {
            "type": kind,
            "company": info.get("company", ""),
            "summary": info.get("summary", ""),
            "matched_application": bool(app),
        }

        if app:
            new_status = STATUS_MAP[kind]
            if new_status:
                tracker.update_status(
                    app["application_id"], new_status, notes=f"Email: {info.get('summary', '')}"
                )
            else:
                tracker.update_status(
                    app["application_id"], "Applied", notes="Confirmation email mili"
                )

        if kind == "interview":
            notifications.notify(
                "interview",
                f"Interview invite: {info.get('company', 'Unknown')}",
                info.get("summary", ""),
                send_email=True,
            )
        elif kind in ("rejection", "selection"):
            notifications.notify(
                "info",
                f"{kind.title()}: {info.get('company', 'Unknown')}",
                info.get("summary", ""),
            )

        report.append(entry)
    return report