import os

from app import config  # .env load
from app.database import session_scope
from app.models import Application, Job
from app.services.email_apply import apply_by_email
from app.services.job_search import add_manual_job

me = os.getenv("SMTP_USER")
if not me:
    raise RuntimeError("SMTP_USER .env mein set nahi hai; self-test cancel.")

URL = "https://example.com/self-test-email-apply"

res = add_manual_job(
    "Email Apply Test",
    "Self Test",
    URL,
    description=f"Send your CV to {me}",
)
if "error" in res:
    raise RuntimeError(f"Test job add nahi hui: {res['error']}")

with session_scope() as db:
    job = db.query(Job).filter(Job.job_url == URL).first()
    if job is None:
        raise RuntimeError("Test job save hui, lekin database mein nahi mili.")
    job_id = job.id

print("Dry run:", apply_by_email(job_id, dry_run=True))

if input(f"\n{me} par asli email bhejni hai? (yes/no): ").strip().lower() == "yes":
    print("Result:", apply_by_email(job_id, dry_run=False))
else:
    print("Cancel.")

if input("\nTest job aur application delete karni hain? (yes/no): ").strip().lower() == "yes":
    with session_scope() as db:
        db.query(Application).filter(Application.job_id == job_id).delete()
        db.query(Job).filter(Job.id == job_id).delete()
    print("Saaf.")
