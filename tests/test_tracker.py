from app.database import session_scope
from app.models import Job
from app.services.tracker import (
    create_application,
    get_summary,
    list_applications,
    update_status,
)

with session_scope() as db:
    job = db.query(Job).order_by(Job.id.desc()).first()
    job_id = job.id

app_id = create_application(job_id)
print("Created application:", app_id)

update_status(app_id, "Applied", notes="Auto-applied via test")
update_status(app_id, "Interview")

print("Summary:", get_summary())
for a in list_applications():
    print("-", a["title"], "|", a["company"], "|", a["status"])
