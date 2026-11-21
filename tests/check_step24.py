"""Step 24 check (read-only)."""
import os, pathlib, urllib.request, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = int(os.environ.get("JOBPILOT_PORT", "8010"))

startup = pathlib.Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs/Startup"
hits = [f.name for f in startup.glob("*")] if startup.exists() else []
mine = [h for h in hits if "jobpilot" in h.lower()]
print(("[OK]   " if mine else "[FAIL] ") + "Startup shortcut", mine if mine else "-> run .\\scripts\\install_autostart.ps1")

for path in ["/api/ping", "/"]:
    try:
        r = urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=5)
        print(f"[OK]   http://127.0.0.1:{PORT}{path} -> {r.status}")
    except Exception as e:
        print(f"[FAIL] http://127.0.0.1:{PORT}{path} -> {e}")

logs = ROOT / "logs"
if logs.exists():
    for f in sorted(logs.glob("*.log")):
        age = int((time.time() - f.stat().st_mtime) / 60)
        lines = f.read_text(encoding="utf-8", errors="ignore").splitlines()
        errs = [l for l in lines[-200:] if "error" in l.lower() or "traceback" in l.lower()]
        print(f"[log]  {f.name}: updated {age} min ago, {len(errs)} error lines in last 200")
        for l in errs[-3:]:
            print("        ", l[:160])
else:
    print("[FAIL] logs/ folder not found (supervisor never ran)")
