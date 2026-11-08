import os
from datetime import datetime, timedelta

from app import config  # .env load
from app.database import session_scope
from app.models import Application, Job
from app.services import followup

me = os.getenv("SMTP_USER")
URL = "https://example.com/followup-self-test"


def cleanup():
    with session_scope() as db:
        for j in db.query(Job).filter(Job.job_url == URL).all():
            db.query(Application).filter(Application.job_id == j.id).delete()
            db.delete(j)


cleanup()  # pichhla adhoora test ho to saaf
with session_scope() as db:
    job = Job(title="Followup Test Role", company="Self Test Co", site="manual",
              job_url=URL, description="test")
    db.add(job)
    db.flush()
    old = datetime.utcnow() - timedelta(days=10)
    app = Application(job_id=job.id, status="Applied", notes=f"Email apply: {me}",
                      applied_at=old, updated_at=old)
    db.add(app)
    db.flush()
    app_id = app.id

try:
    due = [d for d in followup.due_followups(days=7) if d["application_id"] == app_id]
    print("Due follow-up mili:", bool(due), "|", due[0]["job"] if due else "")

    d = followup.draft_followup(app_id, "applied")
    print("\nSubject:", d["subject"])
    print(d["body"])
    print("To apni Gmail hai:", d["to"] == (me or "").lower())

    print("\nGalat address (real):", followup.send_followup(app_id, d["subject"], d["body"], "someone@else.com", dry_run=False))
    print("Dry run:", followup.send_followup(app_id, d["subject"], d["body"], me, dry_run=True))

    if input(f"\n{me} par asli follow-up bhejni hai? (yes/no): ").strip().lower() == "yes":
        print("Real:", followup.send_followup(app_id, d["subject"], d["body"], me, dry_run=False))
        left = [x for x in followup.due_followups(7) if x["application_id"] == app_id]
        print("Bhejne ke baad due mein hai?:", bool(left), "(False hona chahiye)")
finally:
    cleanup()
    print("Test data saaf.")
