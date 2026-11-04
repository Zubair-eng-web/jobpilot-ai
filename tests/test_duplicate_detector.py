from app.database import init_db, session_scope
from app.models import Application, Job
from app.services.duplicate_detector import filter_duplicates, is_duplicate

init_db()

# Pehle ek job par "apply" kar do (test ke liye)
with session_scope() as db:
    job = db.query(Job).filter(Job.job_url == "dup-test-1").first()
    if not job:
        job = Job(
            title="Python Developer",
            company="ABC Pvt Ltd",
            site="linkedin",
            job_url="dup-test-1",
            description="test",
        )
        db.add(job)
        db.flush()
        db.add(Application(job_id=job.id, status="Applied"))

# Same job, alag naam aur site (duplicate hona chahiye)
print("Similar job duplicate?", is_duplicate("Python Dev", "ABC Limited", "other-url"))
# Bilkul alag job (duplicate nahi hona chahiye)
print("Different job duplicate?", is_duplicate("Data Analyst", "XYZ Corp", "new-url"))

# List filter
jobs = [
    {"title": "Python Developer", "company": "ABC Pvt Ltd", "job_url": "u1"},
    {"title": "Data Analyst", "company": "XYZ Corp", "job_url": "u2"},
    {"title": "Data Analyst", "company": "XYZ Corporation", "job_url": "u3"},
]
print("After filter:", [j["title"] + " @ " + j["company"] for j in filter_duplicates(jobs)])
