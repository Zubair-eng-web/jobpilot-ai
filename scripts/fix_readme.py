import pathlib

p = pathlib.Path("README.md")
t = p.read_text(encoding="utf-8")
MARK = "## Current decisions and status (2026-11-21)"
if MARK in t:
    print("README already fixed")
    raise SystemExit

h = "## Port and missed-job catch-up (steps 24 and 25)"
first = t.find(h)
second = t.find(h, first + 1) if first != -1 else -1
if second != -1:
    end = t.find("\n## ", second + 1)
    t = t[:second] + (t[end + 1:] if end != -1 else "")
    print("Removed duplicate section")

t = t.replace("Last updated: 2026-11-17", "Last updated: 2026-11-21")
t = t.replace(
    "Re-run `python -m tests.health_check` and fix it.",
    "The health check was fixed in step 19 (all OK); re-run `python -m tests.health_check` to confirm.",
)
t = t.replace("Open http://127.0.0.1:8000.", "Open http://127.0.0.1:8000 (manual run) or http://127.0.0.1:8010 (auto-start).")

t = t.rstrip() + """

""" + MARK + """

- Decided NOT to do: Docker build and Render deploy (step 21), screenshots and FYP Word report (step 22). Related older items are out of scope.
- Done: steps 1 to 19, FastAPI + Next.js web UI (phases 0 to 9), email monitor hardening (25), failed-job retry (25b).
- Written, needs a real test: auto-start on login (step 24).
- Still to do: real resume and profile.json (step 20), real-data checks of email monitor, career apply and autopilot, final personal scan and private push (step 23).
- Quick state check: `python -m tests.verify_state`
"""
p.write_text(t + "\n", encoding="utf-8")
print("README updated")
