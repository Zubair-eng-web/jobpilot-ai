import os
import re
import smtplib
from email.message import EmailMessage
from pathlib import Path

from app import config
from app.database import session_scope
from app.models import Job
from app.services import tracker
from app.services.auto_apply import applied_today
from app.services.document_generator import generate_documents
from app.services.duplicate_detector import is_duplicate
from app.services.job_matcher import get_latest_resume

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SKIP_PARTS = (
    "noreply",
    "no-reply",
    "donotreply",
    "do-not-reply",
    "example.com",
    "sentry",
    "@indeed.",
    "@linkedin.",
    "@glassdoor.",
    ".png",
    ".jpg",
)


def find_contact_emails(text):
    """Description se HR/apply emails nikalta hai (duplicates aur noreply hata kar)."""
    found = []
    for e in EMAIL_RE.findall(text or ""):
        e = e.lower().rstrip(".")
        if any(p in e for p in SKIP_PARTS) or e in found:
            continue
        found.append(e)
    return found


def _candidate_name(resume):
    """Resume ki pehli line se naam (jaise 'Zubair Ali')."""
    for line in (resume["raw_text"] or "").splitlines():
        if line.strip():
            return line.strip()
    return "Applicant"


def _build_message(to_email, job, name, resume_path, cover_path):
    msg = EmailMessage()
    msg["Subject"] = f"Application for {job['title']} - {name}"
    msg["From"] = os.getenv("SMTP_USER", "")
    msg["To"] = to_email
    msg.set_content(
        f"Dear Hiring Manager,\n\n"
        f"I am applying for the {job['title']} position at {job['company']}. "
        f"Please find my resume and cover letter attached.\n\n"
        f"Thank you for your time and consideration.\n\n"
        f"Sincerely,\n{name}"
    )
    for path in (resume_path, cover_path):
        data = Path(path).read_bytes()
        msg.add_attachment(
            data, maintype="application", subtype="pdf", filename=Path(path).name
        )
    return msg


def _send(msg):
    host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("SMTP_PORT", "465"))
    with smtplib.SMTP_SSL(host, port) as server:
        server.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD"))
        server.send_message(msg)


def apply_by_email(job_id, to_email=None, dry_run=True):
    """
    Job par email se apply. dry_run=True: sirf preview.
    Asli send ke liye dry_run=False aur EMAIL_APPLY_ENABLED=true dono chahiye.
    """
    with session_scope() as db:
        j = db.get(Job, job_id)
        if not j:
            return {"error": f"Job id {job_id} nahi mili."}
        job = {
            "id": j.id,
            "title": j.title,
            "company": j.company,
            "job_url": j.job_url,
            "description": j.description,
        }

    # Recipient: user ne diya ho to wahi, warna description se
    if to_email:
        to_email = to_email.strip().lower()
        if not EMAIL_RE.fullmatch(to_email):
            return {"error": "Email address sahi nahi hai."}
    else:
        found = find_contact_emails(job["description"])
        if not found:
            return {"error": "Description mein HR email nahi mili. User se email maango."}
        to_email = found[0]

    if is_duplicate(job["title"], job["company"], job["job_url"]):
        return {"error": "Is job par pehle se application bani hui hai."}

    subject = f"Application for {job['title']}"
    if dry_run:
        return {
            "dry_run": True,
            "to": to_email,
            "subject": subject,
            "job": f"{job['title']} @ {job['company']}",
            "attachments": "tailored resume PDF + cover letter PDF (send par banengi)",
        }

    # Asli send ke checks
    if not config.EMAIL_APPLY_ENABLED:
        return {"error": "Email apply band hai. .env mein EMAIL_APPLY_ENABLED=true karo."}
    if not (os.getenv("SMTP_USER") and os.getenv("SMTP_PASSWORD")):
        return {"error": "SMTP_USER / SMTP_PASSWORD .env mein set nahi hain."}
    if config.MAX_APPLICATIONS_PER_DAY - applied_today() <= 0:
        return {"error": "Aaj ki daily limit poori ho gayi."}

    resume = get_latest_resume()
    docs = generate_documents(job["id"])
    name = _candidate_name(resume)
    msg = _build_message(
        to_email, job, name, docs["resume_path"], docs["cover_letter_path"]
    )

    try:
        _send(msg)
    except Exception as e:
        return {"error": f"Email nahi gayi: {e}"}

    app_id = tracker.create_application(
        job["id"], docs["resume_path"], docs["cover_letter_path"], status="Applied"
    )
    tracker.update_status(app_id, "Applied", notes=f"Email apply: {to_email}")
    return {"dry_run": False, "sent_to": to_email, "application_id": app_id}
