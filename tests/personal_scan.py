import json
from app.services.github_publish import collect_files

with open("data/profile.json", encoding="utf-8") as f:
    p = json.load(f)

keys = ["full_name", "email", "phone", "address", "date_of_birth", "linkedin", "github", "portfolio"]
needles = {}
for k in keys:
    v = str(p.get(k, "")).strip()
    if len(v) >= 5:
        needles[k] = v.lower()

files, _ = collect_files()
hits = []
for item in files:
    path = item[0] if isinstance(item, tuple) else item
    try:
        text = open(str(path), encoding="utf-8", errors="ignore").read().lower()
    except Exception:
        continue
    for k, v in needles.items():
        if v in text:
            hits.append((str(path), k))

print("Fields checked:", list(needles.keys()))
if hits:
    print("PERSONAL DATA FOUND (value hidden):")
    for path, k in hits:
        print(" -", path, "->", k)
else:
    print("Koi personal data push wali files me nahi mila (good)")
