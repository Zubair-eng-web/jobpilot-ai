from datetime import datetime

from app.database import session_scope
from app.models import Application, Job

VALID_STATUSES = [
    "Queued",
    "NeedsUser",
    "Pending",
    "Applied",
    "Interview",
    "Rejected",
    "Selected",
]


def create_application(job_id, resume_path="", cover_letter_path="", status="Pending"):
    """Nayi application banata hai aur uski id return karta hai."""
    if status not in VALID_STATUSES:
        raise ValueError(f"Status in mein se ho: {VALID_STATUSES}")

    with session_scope() as db:
        if not db.get(Job, job_id):
            raise ValueError(f"Job id {job_id} nahi mili")
        app = Application(
            job_id=job_id,
            status=status,
            resume_path=resume_path,
            cover_letter_path=cover_letter_path,
        )
        db.add(app)
        db.flush()
        return app.id


def update_status(application_id, status, notes=""):
    """Application ka status badalta hai (notes optional)."""
    if status not in VALID_STATUSES:
        raise ValueError(f"Status in mein se ho: {VALID_STATUSES}")

    with session_scope() as db:
        app = db.get(Application, application_id)
        if not app:
            raise ValueError(f"Application id {application_id} nahi mili")
        app.status = status
        app.updated_at = datetime.utcnow()
        if notes:
            app.notes = f"{app.notes}\n{notes}".strip()
        return True


def list_applications(status=None):
    """Saari applications (ya kisi ek status ki) list return karta hai."""
    with session_scope() as db:
        query = db.query(Application, Job).join(Job, Application.job_id == Job.id)
        if status:
            query = query.filter(Application.status == status)
        rows = query.order_by(Application.updated_at.desc()).all()
        return [
            {
                "application_id": a.id,
                "job_id": j.id,
                "title": j.title,
                "company": j.company,
                "site": j.site,
                "status": a.status,
                "match_score": j.match_score,
                "applied_at": a.applied_at.strftime("%Y-%m-%d %H:%M"),
                "updated_at": a.updated_at.strftime("%Y-%m-%d %H:%M"),
            }
            for a, j in rows
        ]


def get_summary():
    """Har status ke kitne applications hain, uska count."""
    summary = {s: 0 for s in VALID_STATUSES}
    for item in list_applications():
        summary[item["status"]] += 1
    return summary