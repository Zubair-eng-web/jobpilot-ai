from app.services.job_search import search_jobs

queries = [
    ("React Developer", "Karachi", 720),
    ("Web Developer", "Karachi", 720),
    ("Intern", "Karachi", 720),
    ("React Developer", "Pakistan", 720),
]

for term, loc, hours in queries:
    jobs = search_jobs(
        term,
        loc,
        results_per_site=10,
        hours_old=hours,
        sites=["indeed"],
        country="Pakistan",
    )
    print(f"{term} | {loc} | {hours}h -> {len(jobs)} jobs")
    for j in jobs[:3]:
        print("   -", j["title"], "|", j["company"])
