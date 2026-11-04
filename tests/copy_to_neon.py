import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import config
from app.models import Job, Resume

neon = os.getenv("NEON_URL", "").strip()
if not neon:
    raise SystemExit(".env mein NEON_URL set karo")
if neon.startswith("postgres://"):
    neon = neon.replace("postgres://", "postgresql://", 1)
if not config.DATABASE_URL.startswith("sqlite"):
    raise SystemExit("Source local sqlite hona chahiye. .env se DATABASE_URL hata do.")

src = sessionmaker(bind=create_engine(config.DATABASE_URL))()
dst = sessionmaker(bind=create_engine(neon, pool_pre_ping=True))()

copied_resume = 0
latest = src.query(Resume).order_by(Resume.id.desc()).first()
if latest and dst.query(Resume).count() == 0:
    dst.add(Resume(
        file_path=latest.file_path, raw_text=latest.raw_text, skills=latest.skills,
        education=latest.education, experience=latest.experience,
        missing_skills=latest.missing_skills, preferences=latest.preferences,
    ))
    copied_resume = 1

existing = {u for (u,) in dst.query(Job.job_url).all()}
copied_jobs = 0
for j in src.query(Job).all():
    url = j.job_url or ""
    if url in existing or "example.com" in url or url.startswith("dup-test"):
        continue
    dst.add(Job(
        title=j.title, company=j.company, location=j.location, site=j.site,
        job_url=url, description=j.description, match_score=j.match_score,
        match_details=j.match_details,
    ))
    copied_jobs += 1

dst.commit()
print("Resume copy hua:", copied_resume)
print("Jobs copy hui  :", copied_jobs)
print("Neon mein ab   : resumes =", dst.query(Resume).count(), "| jobs =", dst.query(Job).count())
