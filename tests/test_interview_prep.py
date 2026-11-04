import json

from app.database import session_scope
from app.models import Job
from app.services.interview_prep import generate_interview_prep

with session_scope() as db:
    job = (
        db.query(Job)
        .filter(Job.description != "")
        .order_by(Job.match_score.desc())
        .first()
    )
    job_id, title = job.id, job.title

print("Interview prep for:", title)
prep = generate_interview_prep(job_id, num_questions=8)
print(json.dumps(prep, indent=2, ensure_ascii=False))
