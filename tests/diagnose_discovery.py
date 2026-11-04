from app.services.discovery import (
    _loc_ok,
    _remotive,
    _title_ok,
    load_sources,
)

src = load_sources()
for term in src["remotive_search"]:
    print(f"\n=== remotive:{term} ===")
    for job in _remotive(term):
        title_ok = _title_ok(job["title"], src)
        location_ok = _loc_ok(job["location"], src)
        print(
            f"title_ok={title_ok!s:5} loc_ok={location_ok!s:5} | "
            f"{job['title'][:45]} | {job['location']}"
        )
