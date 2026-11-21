"""Read-only project state check. Changes nothing."""
import json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ok_all = True

def report(name, ok, note=""):
    global ok_all
    ok_all = ok_all and ok
    print(("[OK]   " if ok else "[FAIL] ") + name + (f"  -> {note}" if note else ""))

def read_env():
    env = {}
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env

env = read_env()
report(".env exists", (ROOT / ".env").exists())
for k in ["GEMINI_API_KEY", "SECRETS_KEY", "APP_PASSWORD"]:
    report(f"{k} set", bool(env.get(k)), "" if env.get(k) else "missing in .env")
for k in ["AUTO_APPLY_ENABLED", "EMAIL_APPLY_ENABLED", "AUTOPILOT_ENABLED", "FOLLOWUP_SEND_ENABLED"]:
    report(f"{k} is off", env.get(k, "false").lower() != "true", env.get(k, "(unset = false)"))

prof = ROOT / "data" / "profile.json"
if prof.exists():
    try:
        json.loads(prof.read_text(encoding="utf-8"))
        report("data/profile.json valid JSON", True)
    except Exception as e:
        report("data/profile.json valid JSON", False, str(e))
else:
    report("data/profile.json exists", False, "step 20 pending")

temp_hits = []
data = ROOT / "data"
if data.exists():
    for f in data.rglob("*"):
        if f.is_file() and f.suffix.lower() in {".txt", ".md", ".json"}:
            try:
                if "[TEMP]" in f.read_text(encoding="utf-8", errors="ignore"):
                    temp_hits.append(str(f.relative_to(ROOT)))
            except Exception:
                pass
report("no [TEMP] placeholder in data text files", not temp_hits, ", ".join(temp_hits))
print("       (PDF/DOCX resumes are not scanned here)")

gi = (ROOT / ".gitignore").read_text(encoding="utf-8", errors="ignore") if (ROOT / ".gitignore").exists() else ""
for item in [".env", "data/", "venv"]:
    report(f".gitignore has {item}", item in gi)

for mod in ["tests.health_check", "tests.preflight local"]:
    r = subprocess.run([sys.executable, "-m", *mod.split()], cwd=ROOT, capture_output=True, text=True)
    report(f"python -m {mod}", r.returncode == 0)
    if r.returncode != 0:
        print((r.stdout + r.stderr)[-600:])

print("\nOVERALL:", "ALL GOOD" if ok_all else "SOME ITEMS NEED ATTENTION")
