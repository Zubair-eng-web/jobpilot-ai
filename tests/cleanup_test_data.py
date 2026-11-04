from app.database import session_scope
from app.models import Application, HumanTask, Job, Notification

with session_scope() as db:
    db.query(HumanTask).delete()
    db.query(Notification).delete()
    db.query(Application).delete()
    db.query(Job).filter(
        Job.job_url.in_(["https://example.com/job/1", "dup-test-1"])
    ).delete(synchronize_session=False)

print("Test data saaf. Asli jobs aur resume safe hain.")
