import email
import hashlib
import imaplib
import json
import os
import re
import time
from datetime import datetime, timedelta
from email.header import decode_header, make_header

from app import config  # .env load karne ke liye
from app.database import session_scope
from app.llm import generate_json
from app.models import Application, Job
from app.services import notifications, tracker

PROCESSED_FILE = config.DATA_DIR / "processed_emails.txt"
FAILURES_FILE = config.DATA_DIR / "email_failures.json"
MAX_FAILS = 3  # ek email itni baar permanent error se fail ho to chhod dete hain

# Inki emails Gemini ko kabhi nahi jati: bank, social, newsletters, job alerts.
# (Job alerts alert_reader sambhalta hai.) Zarurat ho to is list mein naam badha do.
BLOCKED_SENDERS = (
    "nayapay", "bank", "jazzcash", "easypaisa", "paypal", "payoneer",
    "pinterest", "tiktok", "facebook", "instagram", "youtube", "quora",
    "freecodecamp", "unstop", "glassdoor", "jobalert",
)
ALERT_SUBJECT = re.compile(
    r"(job alerts?|new jobs?\b|\b\d+\s+(?:more\s+)?(?:new\s+)?jobs?\b|jobs? for you|recommended jobs?|apply now)",
    re.IGNORECASE,
)
# Email Gemini tak tabhi jati hai jab usme job-application jaisi baat ho
JOB_WORDS = (
    "your application", "application received", "application status", "application for",
    "thank you for applying", "thanks for applying", "for applying", "you applied",
    "applied to", "applied for", "interview", "assessment", "coding challenge",
    "take-home", "next steps", "shortlisted", "we regret", "unfortunately",
    "not selected", "not moving forward", "other candidates", "move forward",
    "offer letter", "job offer", "pleased to offer", "schedule a call",
    "recruiter", "talent acquisition", "hiring team", "hiring manager",
)

STATUS_MAP = {
    "confirmation": None,       # status wahi rehta hai, sirf note
    "interview": "Interview",
    "rejection": "Rejected",
    "selection": "Selected",
}


def _load_processed():
    if PROCESSED_FILE.exists():
        return set(PROCESSED_FILE.read_text(encoding="utf-8", errors="ignore").split("\n"))
    return set()


def _mark_processed(message_id):
    with open(PROCESSED_FILE, "a", encoding="utf-8") as f:
        f.write(message_id + "\n")


def _load_failures():
    try:
        return json.loads(FAILURES_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_failures(data):
    try:
        FAILURES_FILE.write_text(json.dumps(data), encoding="utf-8")
    except Exception as e:
        print(f"[email_monitor] failures file save skip: {e}")


def _decode(value):
    """Header ko safe tareeqe se str banata hai (galat charset par crash nahi)."""
    if not value:
        return ""
    raw = str(value)
    try:
        return str(make_header(decode_header(raw)))
    except Exception:
        pass
    try:
        out = ""
        for text, enc in decode_header(raw):
            if isinstance(text, bytes):
                try:
                    out += text.decode(enc or "utf-8", errors="ignore")
                except (LookupError, TypeError):
                    out += text.decode("utf-8", errors="ignore")
            else:
                out += text
        return out
    except Exception:
        return raw


def _part_text(part):
    payload = part.get_payload(decode=True)
    if not payload:
        return ""
    charset = part.get_content_charset() or "utf-8"
    try:
        return payload.decode(charset, errors="ignore")
    except (LookupError, TypeError):
        return payload.decode("utf-8", errors="ignore")


def _html_to_text(html):
    html = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", html)
    html = re.sub(r"(?s)<[^>]+>", " ", html)
    html = html.replace("&nbsp;", " ").replace("&#160;", " ")
    return re.sub(r"\s+", " ", html).strip()


def _body(msg):
    """Email ka text. Sirf HTML ho to usse text banata hai. Links <link> se badal deta hai."""
    plain, html = "", ""
    for part in msg.walk():
        if part.is_multipart():
            continue
        ctype = part.get_content_type()
        if ctype == "text/plain" and not plain:
            plain = _part_text(part)
        elif ctype == "text/html" and not html:
            html = _part_text(part)
    text = plain.strip() or _html_to_text(html)
    return re.sub(r"https?://\S+", "<link>", text)


def _message_id(msg, sender, subject):
    mid = str(msg.get("Message-ID") or "").strip()
    if mid:
        return mid
    raw = "|".join([sender, subject, str(msg.get("Date") or "")])
    return "gen-" + hashlib.sha1(raw.encode("utf-8", errors="ignore")).hexdigest()[:24]


def _blocked(sender, subject):
    s = (sender or "").lower()
    if any(b in s for b in BLOCKED_SENDERS):
        return True
    return bool(ALERT_SUBJECT.search(subject or ""))


def _looks_like_job_mail(subject, body):
    text = ((subject or "") + " " + (body or "")).lower()
    return any(word in text for word in JOB_WORDS)


def _is_transient(err):
    text = str(err).upper()
    keys = ("UNAVAILABLE", "RESOURCE_EXHAUSTED", "OVERLOADED", "HIGH DEMAND", "QUOTA",
            "RATE LIMIT", "DEADLINE_EXCEEDED", "TIMED OUT", "TIMEOUT", "CONNECTION")
    return any(k in text for k in keys)


def fetch_unread_emails(limit=20, since_days=7, scan_limit=150, include_read=True):
    """Pichhle kuch din ki job-jaisi emails laata hai. Read-only: kuch bhi 'read' mark nahi hota."""
    host = os.getenv("IMAP_HOST")
    user = os.getenv("IMAP_USER")
    password = os.getenv("IMAP_PASSWORD")
    if not (host and user and password):
        raise ValueError(".env mein IMAP_HOST, IMAP_USER, IMAP_PASSWORD set karo")

    since = (datetime.now() - timedelta(days=since_days)).strftime("%d-%b-%Y")
    criteria = f'(SINCE "{since}")' if include_read else f'(UNSEEN SINCE "{since}")'
    emails = []
    skipped = 0

    with imaplib.IMAP4_SSL(host, int(os.getenv("IMAP_PORT") or 993), timeout=30) as mail:
        mail.login(user, password)
        mail.select("INBOX", readonly=True)
        _, data = mail.search(None, criteria)
        ids = data[0].split()[-scan_limit:]
        for i in reversed(ids):  # sabse nayi pehle
            if len(emails) >= limit:
                break
            try:
                _, head = mail.fetch(i, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT)])")
                if not head or not isinstance(head[0], tuple):
                    continue
                hdr = email.message_from_bytes(head[0][1])
                sender = _decode(hdr.get("From"))
                subject = _decode(hdr.get("Subject"))
                if _blocked(sender, subject):
                    skipped += 1
                    continue
                _, body_data = mail.fetch(i, "(BODY.PEEK[])")
                if not body_data or not isinstance(body_data[0], tuple):
                    continue
                msg = email.message_from_bytes(body_data[0][1])
                text = _body(msg)
                if not _looks_like_job_mail(subject, text[:6000]):
                    skipped += 1
                    continue
                emails.append(
                    {
                        "message_id": _message_id(msg, sender, subject),
                        "sender": sender,
                        "subject": subject,
                        "body": text[:1500],
                    }
                )
            except Exception as e:
                print(f"[email_monitor] ek email skip ({type(e).__name__}): {e}")
    print(f"[email_monitor] job-jaisi emails: {len(emails)}, filter se hataayi: {skipped}")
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
    info = generate_json(
        prompt,
        system_instruction="You classify job-related emails. Return only valid JSON.",
    )
    if isinstance(info, list) and info and isinstance(info[0], dict):
        info = info[0]
    if not isinstance(info, dict):
        return {"type": "other", "company": "", "job_title": "", "summary": ""}
    return info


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


def _handle(info):
    """Classification ke baad tracker/notification ka kaam. Entry ya None return karta hai."""
    kind = info.get("type", "other")
    if kind not in STATUS_MAP:
        return None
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
            tracker.update_status(app["application_id"], new_status, notes=f"Email: {info.get('summary', '')}")
        else:
            tracker.update_status(app["application_id"], "Applied", notes="Confirmation email mili")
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
    return entry


def check_emails(limit=20, since_days=7):
    """Agent aur scheduler isi ko call karenge. Report return karta hai."""
    report = []
    processed = _load_processed()
    failures = _load_failures()
    busy_in_row = 0
    for mail in fetch_unread_emails(limit, since_days):
        mid = mail.get("message_id", "")
        if mid in processed:
            continue
        try:
            info = classify_email(mail)
        except Exception as e:
            if _is_transient(e):
                busy_in_row += 1
                print(f"[email_monitor] Gemini busy, baad mein dobara try hoga: {e}")
                if busy_in_row >= 2:
                    print("[email_monitor] Gemini abhi busy hai, baqi emails agli baar")
                    break
                continue
            failures[mid] = failures.get(mid, 0) + 1
            print(f"[email_monitor] classify fail ({failures[mid]}/{MAX_FAILS}): {e}")
            if failures[mid] >= MAX_FAILS:
                _mark_processed(mid)
                processed.add(mid)
                print("[email_monitor] ye email chhod di (baar baar fail)")
            _save_failures(failures)
            continue
        busy_in_row = 0
        _mark_processed(mid)
        processed.add(mid)
        time.sleep(4.5)  # free tier: 15 requests/minute
        try:
            entry = _handle(info)
        except Exception as e:
            print(f"[email_monitor] email handle skip: {e}")
            continue
        if entry:
            report.append(entry)
    return report
