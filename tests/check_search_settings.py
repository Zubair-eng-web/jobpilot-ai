"""Checks the job-search settings in .env (no network). Usage: python -m tests.check_search_settings"""
import os
import sys
from pathlib import Path

env_file = Path(".env")
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

term = os.getenv("SEARCH_TERM", "").strip()
loc = os.getenv("SEARCH_LOCATION", "").strip()
countries = [c.strip() for c in os.getenv("SEARCH_COUNTRY", "USA").split(",") if c.strip()]
print("SEARCH_TERM:", term or "(empty -> Indeed search is skipped)")
print("SEARCH_LOCATION:", loc or "(empty)")

Country = None
for mod in ("jobspy.model", "jobspy"):
    try:
        Country = getattr(__import__(mod, fromlist=["Country"]), "Country")
        break
    except Exception:
        continue

bad = 0
for c in countries:
    if Country is None:
        print("[?]    " + c + " (jobspy Country not importable, cannot verify)")
        continue
    try:
        Country.from_string(c)
        print("[OK]   " + c)
    except Exception as e:
        bad += 1
        print("[FAIL] " + c + " -> " + str(e)[:700])
sys.exit(1 if bad else 0)
