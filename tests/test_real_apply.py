from urllib.parse import urlsplit

from app.database import session_scope
from app.models import Job
from app.services.auto_apply import run_auto_apply


def _is_restricted_job(job):
    site = (job.site or "").strip().lower()
    host = (urlsplit(job.job_url or "").hostname or "").lower()
    restricted_domains = ("indeed.com", "linkedin.com")
    return site in {"indeed", "linkedin"} or any(
        host == domain or host.endswith(f".{domain}")
        for domain in restricted_domains
    )


with session_scope() as db:
    rows = db.query(Job).order_by(Job.match_score.desc()).limit(15).all()
    for j in rows:
        print(f"id={j.id:3d} | {j.match_score:4.0f}% | {j.title} | {j.company}")
        print("         ", j.job_url)

try:
    job_id = int(input("\nTest job ka id likho: "))
except ValueError:
    print("Invalid job id. Cancel.")
    raise SystemExit(1)

with session_scope() as db:
    job = db.get(Job, job_id)
    if job is None:
        print(f"Job id {job_id} nahi mili. Cancel.")
        raise SystemExit(1)
    if _is_restricted_job(job):
        print("Indeed/LinkedIn listings par test nahi karna. Cancel.")
        raise SystemExit(1)
    if not job.job_url:
        print("Is job ka URL nahi hai. Cancel.")
        raise SystemExit(1)
    print("Selected:", job.title, "|", job.company, "|", job.job_url)

print("\n--- Dry run ---")
preview = run_auto_apply(dry_run=True, job_id=job_id)
print(preview)

if preview.get("error") or not preview.get("would_apply"):
    print("Dry run mein apply ke liye job select nahi hui. Cancel.")
    raise SystemExit(1)

if any(candidate["id"] != job_id for candidate in preview["would_apply"]):
    print("Dry run ne expected job select nahi ki. Cancel.")
    raise SystemExit(1)

if input("\nAsli apply karna hai? (yes/no): ").strip().lower() == "yes":
    print(run_auto_apply(dry_run=False, job_id=job_id))
else:
    print("Cancel.")
