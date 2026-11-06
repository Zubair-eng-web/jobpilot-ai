from app.services import alert_reader as ar

r = ar.run_alert_reader(since_days=7, dry_run=True, use_ai=False)
for p, s in r["stats"].items():
    print(p, s)
print("Nayi jobs (abhi save nahi hongi):", r["new"])

jobs = ar.list_alert_jobs(50)
print("\nSaved alert jobs:", len(jobs))
for j in jobs[:20]:
    print(f"  id={j['job_id']} | {j['site']} | {j['title'][:70]}")
