from app.database import init_db
from app.services.job_search import search_and_save

init_db()

result = search_and_save(
    "Python Developer",
    location="Karachi",
    results_per_site=5,
    country="Pakistan",
)

print("Found:", result["found"], "| New:", result["new"])
for job in result["jobs"][:5]:
    print("-", job["title"], "|", job["company"], "|", job["site"])
