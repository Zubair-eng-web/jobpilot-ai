from app.database import session_scope
from app.models import Application, Job
from app.services.alert_reader import ALERT_UNSCORED, LOCATION_PLATFORMS
from app.services.discovery import _has_word, load_sources
from app.services.platforms import job_key

src = load_sources()
places = [w for w in src.get("locations", []) if w.lower() != "global"]

with session_scope() as db:
    applied = {r[0] for r in db.query(Application.job_id).all()}
    rows = db.query(Job).filter(Job.match_score == ALERT_UNSCORED).order_by(Job.id).all()
    seen, remove, wrong, dup = set(), [], 0, 0
    for j in rows:
        if j.id in applied:
            continue
        if j.site in LOCATION_PLATFORMS and not _has_word(j.title, places):
            remove.append((j.id, j.title))
            wrong += 1
            continue
        k = job_key(j.job_url) or (j.site, (j.title or "").lower())
        if k in seen:
            remove.append((j.id, j.title))
            dup += 1
            continue
        seen.add(k)
    total = len(rows)

print(f"Alert jobs: {total} | rahengi: {total - len(remove)} | hategi: {len(remove)} "
      f"(galat jagah {wrong}, duplicate {dup})")
for i, t in remove[:10]:
    print("  hatayi jayegi:", i, "|", (t or "")[:70])

if remove and input("\nIn jobs ko delete karna hai? (yes/no): ").strip().lower() == "yes":
    ids = [i for i, _ in remove]
    with session_scope() as db:
        db.query(Job).filter(Job.id.in_(ids)).delete(synchronize_session=False)
    print("Delete hui:", len(ids))
else:
    print("Kuch delete nahi hua.")
