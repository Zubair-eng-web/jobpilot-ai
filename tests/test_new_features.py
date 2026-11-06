from types import SimpleNamespace as NS

from app.services.job_filters import filter_jobs, search
from app.services.expiry import check_url
from app.services.followup import build_prompt, find_stale

jobs = [
    NS(id=1, title="Python Intern", company="A", location="Karachi, Pakistan", description="", site="x", match_score=70),
    NS(id=2, title="AI Engineer (Remote)", company="B", location="Remote", description="", site="x", match_score=85),
    NS(id=3, title="ML Engineer", company="C", location="Berlin, Germany", description="", site="x", match_score=60),
    NS(id=4, title="Backend Dev", company="D", location="Lahore", description="onsite", site="x", match_score=50),
]

assert [j.id for j in filter_jobs(jobs, remote=True)] == [2]
assert [j.id for j in filter_jobs(jobs, internship=True)] == [1]
assert [j.id for j in filter_jobs(jobs, international=True)] == [3]
assert [j.id for j in filter_jobs(jobs, onsite=True)] == [1, 3, 4]
assert [j.id for j in filter_jobs(jobs, min_score=65)] == [1, 2]
print("filters OK")

assert check_url("https://www.linkedin.com/jobs/view/1")[0] == "unknown"
assert check_url("not-a-url")[0] == "unknown"
print("expiry (offline checks) OK")

p = build_prompt("AI Engineer", "Acme", 8, "Test Name")
assert "Test Name" in p and "Do not invent" in p
print("followup prompt OK")

print("DB jobs sample:", len(search(limit=5)))
print("stale applications:", find_stale(7))
print("DB access OK")
