import os
import smtplib
from email.message import EmailMessage

from app import config  # .env load karne ke liye
from app.database import session_scope
from app.models import Notification

KINDS = ["new_jobs", "interview", "deadline", "action_needed", "info"]


def _send_email(subject, body):
    """Email settings .env mein hon tabhi bhejta hai. Warna chup-chaap skip."""
    host = os.getenv("SMTP_HOST")
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    to = os.getenv("NOTIFY_EMAIL_TO") or user
    if not (host and user and password and to):
        return False

    try:
        msg = EmailMessage()
        msg["Subject"] = f"[JobPilot] {subject}"
        msg["From"] = user
        msg["To"] = to
        msg.set_content(body)
        with smtplib.SMTP_SSL(host, int(os.getenv("SMTP_PORT", "465"))) as server:
            server.login(user, password)
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"[notifications] email fail: {e}")
        return False


def notify(kind, title, message="", send_email=False):
    """Nayi notification banata hai. send_email=True ho to email bhi bhejta hai."""
    if kind not in KINDS:
        raise ValueError(f"kind in mein se ho: {KINDS}")

    with session_scope() as db:
        n = Notification(kind=kind, title=title, message=message)
        db.add(n)
        db.flush()
        notification_id = n.id

    if send_email:
        _send_email(title, message or title)
    return notification_id


def get_unread():
    """Saari unread notifications (nayi pehle)."""
    with session_scope() as db:
        rows = (
            db.query(Notification)
            .filter(Notification.is_read == 0)
            .order_by(Notification.id.desc())
            .all()
        )
        return [
            {
                "id": n.id,
                "kind": n.kind,
                "title": n.title,
                "message": n.message,
                "created_at": n.created_at.strftime("%Y-%m-%d %H:%M"),
            }
            for n in rows
        ]


def mark_read(notification_id):
    with session_scope() as db:
        n = db.get(Notification, notification_id)
        if not n:
            raise ValueError(f"Notification {notification_id} nahi mili")
        n.is_read = 1
        return True


def mark_all_read():
    with session_scope() as db:
        db.query(Notification).filter(Notification.is_read == 0).update({"is_read": 1})
        return True