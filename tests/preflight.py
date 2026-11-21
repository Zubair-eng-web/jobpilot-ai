"""Pre-flight check. Usage: python -m tests.preflight [local|online]"""
import os
import sys
from pathlib import Path

env_file = Path(".env")
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

mode = sys.argv[1] if len(sys.argv) > 1 else "local"
online = mode == "online"
results = []


def check(name, ok, hint="", must=True):
    status = "OK" if ok else ("FAIL" if must else "WARN")
    results.append((status, name, hint))


for flag in ("AUTO_APPLY_ENABLED", "EMAIL_APPLY_ENABLED", "AUTOPILOT_ENABLED", "FOLLOWUP_SEND_ENABLED"):
    val = os.getenv(flag, "false").strip().lower()
    check(flag + " is off", val in ("", "false", "0", "no"), "set " + flag + "=false")

check("GEMINI_API_KEY set", bool(os.getenv("GEMINI_API_KEY")), "add it to .env or the key panel")
check("SECRETS_KEY strong (32+ chars)", len(os.getenv("SECRETS_KEY", "")) >= 32, "use long random text", must=online)
check("APP_PASSWORD set", bool(os.getenv("APP_PASSWORD")), "login is disabled without it", must=online)
check("CANDIDATE_NAME set", bool(os.getenv("CANDIDATE_NAME")), "needed on hosts like Render", must=online)
db = os.getenv("DATABASE_URL", "")
check("DATABASE_URL is Postgres", db.startswith("postgres"), "online needs persistent Postgres", must=online)

gi = Path(".gitignore").read_text(encoding="utf-8") if Path(".gitignore").exists() else ""
for item in (".env", "data/", "venv"):
    check(".gitignore has " + item, item in gi, "add '" + item + "' to .gitignore")

for f in ("Dockerfile", "requirements.txt", "web/package.json"):
    check(f + " exists", Path(f).exists(), "file missing")

print("Preflight mode:", mode)
for status, name, hint in results:
    line = "[" + status + "] " + name
    if status != "OK" and hint:
        line += "  -> " + hint
    print(line)

failed = [r for r in results if r[0] == "FAIL"]
print("\nResult:", "FAILED (" + str(len(failed)) + ")" if failed else "PASSED")
sys.exit(1 if failed else 0)
