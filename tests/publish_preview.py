import json
from app.services.github_publish import preview, collect_files

pv = preview()
print("Preview keys:", list(pv.keys()))
files, excluded = collect_files()
print("Files to push:", len(files), "| excluded:", excluded)
bak = [str(f) for f in files if ".bak" in str(f).lower()]
print("Backup files inside push list:", bak if bak else "none (good)")
risky = [str(f) for f in files if any(w in str(f).lower() for w in ("profile", "resume", "cv", "answer"))]
print("Files with personal-looking names:", risky if risky else "none")
for k in ("secrets", "secret_findings", "findings", "warnings"):
    if k in pv:
        print(k, ":", pv[k])
