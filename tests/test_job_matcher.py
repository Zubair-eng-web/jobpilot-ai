from app.services.job_matcher import match_jobs

results = match_jobs()

for r in results:
    flag = "APPLY" if r["qualifies"] else "skip"
    print(f'{r["score"]:5.1f}% [{flag}] {r["title"]} | {r["company"]}')
    print("      ", r["reason"])
