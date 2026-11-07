from app.services.job_filters import search
from app.services.expiry import load_expired, save_expired

print("All saved jobs:", len(search(limit=500, include_expired=True)))
print("Remote:", len(search(remote=True, limit=500)))
print("Internship:", len(search(internship=True, limit=500)))
print("Remote internship:", len(search(remote=True, internship=True, limit=500)))
print("International:", len(search(international=True, limit=500)))
for j in search(remote=True, limit=5):
    print(" -", j["id"], j["title"], "|", j["company"], "| score", j["score"])
