from app.database import session_scope
from app.models import Job
from app.services.document_generator import generate_documents

# Sabse zyada score wali job chuno
with session_scope() as db:
    job = db.query(Job).order_by(Job.match_score.desc()).first()
    job_id, title = job.id, job.title

print("Documents ban rahe hain:", title)
paths = generate_documents(job_id)
print(paths)
