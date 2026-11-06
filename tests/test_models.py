import uuid
_UNIQ_URL = 'https://example.com/job/' + uuid.uuid4().hex
from app.database import init_db, session_scope
from app.models import Job, Application

init_db()

with session_scope() as db:
    job = Job(
        title="Python Developer",
        company="Test Co",
        location="Remote",
        site="linkedin",
        job_url=_UNIQ_URL,
        description="Python, SQL",
        match_score=85,
    )
    db.add(job)
    db.flush()
    db.add(Application(job_id=job.id, status="Pending"))

with session_scope() as db:
    print("Jobs:", db.query(Job).count())
    print("Applications:", db.query(Application).count())
