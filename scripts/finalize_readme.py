import pathlib, re, shutil

p = pathlib.Path("README.md")
shutil.copy(p, "README.md.bak")
t = p.read_text(encoding="utf-8")
log = []

def replace_text(old, new, name):
    global t
    if old in t:
        t = t.replace(old, new)
        log.append(f"[done]    {name}")
    else:
        log.append(f"[skipped] {name} (text not found or already changed)")

def replace_section(start, new_block, name):
    """Replace from `start` heading up to the next '## ' heading (or end of file)."""
    global t
    i = t.find(start)
    if i == -1:
        log.append(f"[skipped] {name} (heading not found)")
        return
    j = t.find("\n## ", i + len(start))
    t = t[:i] + new_block.rstrip() + "\n" + (t[j:] if j != -1 else "")
    log.append(f"[done]    {name}")

# 1. Project status: replace the outdated "Still to do" list
replace_section(
    "### Still to do (planned for later)",
    """### Still to do (planned for later)

- Real resume and profile.json (autopilot refuses to run while the [TEMP] line is in the resume).
- Verify email monitor, career-page apply and autopilot on real data; tune alert parsers.
- Final personal data scan and private GitHub push (python -m tests.personal_scan, then python -m tests.test_github_push).

### Decided not to do

- Render / Docker deployment (the Dockerfile exists but is not built or deployed).
- Screenshots and the FYP Word report.
""",
    "Project status: still-to-do list",
)

# 2. Phase 10 row
replace_text(
    "In progress: multi-stage Dockerfile written; Docker build and Render deploy not verified",
    "Partly done: tests and README finished; multi-stage Dockerfile written but Docker build and Render deploy were skipped by decision",
    "Roadmap phase 10 status",
)

# 3. Outdated known-gap line
replace_text(
    "- Known gap: a job that catches its own error is still recorded as run for that day, so a failed day is not retried yet.",
    "- The earlier gap (a failed job counted as run for the day) was fixed in step 25b.",
    "Known-gap line",
)

# 4. Added steps table
replace_section(
    "## Added steps",
    """## Added steps

| Step | Work | Status |
|---|---|---|
| 24 | Auto-start on login with crash restart and logs | Done (API on port 8010 verified, logs clean) |
| 25 | Email monitor hardening, daily job email check | Done (real-email accuracy not verified yet) |
| 25b | Failed-job retry, multi-country search | Done |
""",
    "Added steps table",
)

# 5. Remaining tasks
replace_section(
    "## Remaining tasks",
    """## Remaining tasks

Code side: all done (push script excludes, test runner, ARCHITECTURE and DEMO_SCRIPT docs).

Needs you (real data):
1. Real resume and data/profile.json: upload a real text-based PDF or DOCX, remove data/uploads/my_resume_temp.pdf. Autopilot refuses while the [TEMP] line is in the resume. Check with `python -m tests.check_step20`.
2. Personal data scan and final private push: `python -m tests.personal_scan`, then `python -m tests.test_github_push`.
3. Later, stays unverified until tested on real data: email monitor, career-page apply, autopilot real submit, LinkedIn/Rozee/Mustakbil parsers.

Skipped by decision: Docker build and Render deploy, screenshots, FYP Word report.
""",
    "Remaining tasks",
)

# 6. Replace the temporary status block with a final one
replace_section(
    "## Current decisions and status (2026-11-21)",
    """## Final status (2026-11-21)

- Done: steps 1 to 19, 24, 25 and 25b; FastAPI + Next.js web UI (phases 0 to 9); tests and preflight pass; all safety flags are off.
- Auto-start verified: JobPilot serves at http://127.0.0.1:8010 and logs are clean.
- Pending: real resume (step 20) and final private push (step 23).
- Not verified on real data: email monitor, career-page apply, autopilot, LinkedIn/Rozee/Mustakbil parsers.
- Skipped by decision: Render/Docker deploy, screenshots, FYP report.
""",
    "Final status block",
)

# 7. Check scripts section (before ## Scheduler)
if "## Check scripts" not in t:
    block = """## Check scripts

| Command | Purpose |
|---|---|
| `python -m tests.verify_state` | Read-only overall check: .env, safety flags, profile.json, .gitignore, health check, preflight |
| `python -m tests.check_step20` | Lists empty profile fields and resume files containing [TEMP] (no personal values printed) |
| `python -m tests.check_step24` | Checks the Startup shortcut, port 8010 and recent log errors |

"""
    k = t.find("## Scheduler\n")
    if k != -1:
        t = t[:k] + block + t[k:]
        log.append("[done]    Check scripts section")
    else:
        log.append("[skipped] Check scripts section (## Scheduler not found)")
else:
    log.append("[skipped] Check scripts section (already present)")

# 8. Deployment note
if "Deployment was skipped by decision." not in t:
    replace_text(
        "A live Render deployment is not confirmed yet.",
        "A live Render deployment is not confirmed. Deployment was skipped by decision.",
        "Deployment note",
    )

t = re.sub(r"\n{3,}", "\n\n", t).rstrip() + "\n"
p.write_text(t, encoding="utf-8")
print("\n".join(log))
print("\nBackup saved as README.md.bak")
