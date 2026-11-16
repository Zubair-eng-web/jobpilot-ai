import subprocess
import sys
import time
from datetime import datetime

SAFE_TESTS = [
    "tests.test_new_features",
    "tests.test_github_create",
    "tests.test_api",
    "tests.test_api_phase3",
    "tests.test_github_bugscan",
    "tests.test_github_private",
    "tests.test_agent_prompt",
    "tests.test_config",
    "tests.test_models",
    "tests.test_database",
    "tests.test_duplicate_detector",
    "tests.test_tracker",
    "tests.test_human_in_loop",
    "tests.test_autopilot",
    "tests.test_platforms",
    "tests.test_account_api",
    "tests.test_ops_api",
    "tests.test_approvals_api",
    "tests.test_phase6b_api",
    "tests.health_check",
]

rows = []
for mod in SAFE_TESTS:
    t = time.time()
    try:
        p = subprocess.run([sys.executable, "-m", mod], capture_output=True,
                           text=True, timeout=180, encoding="utf-8", errors="replace")
        ok = p.returncode == 0
        tail = (p.stdout + p.stderr).strip().splitlines()[-1:] or [""]
        note = tail[0][:90]
    except subprocess.TimeoutExpired:
        ok, note = False, "timeout"
    except Exception as e:
        ok, note = False, str(e)[:90]
    rows.append((mod, ok, round(time.time() - t, 1), note))
    print(("PASS " if ok else "FAIL ") + mod)

passed = sum(1 for r in rows if r[1])
lines = ["# Test Results", "",
         "Generated: " + datetime.now().strftime("%Y-%m-%d %H:%M"), "",
         "Passed " + str(passed) + " of " + str(len(rows)), "",
         "| Test | Result | Seconds | Last line |", "|---|---|---|---|"]
for mod, ok, sec, note in rows:
    lines.append("| " + mod + " | " + ("PASS" if ok else "FAIL") + " | " + str(sec) +
                 " | " + note.replace("|", "/") + " |")
lines += ["", "Excluded on purpose (real network or real apply): test_alert_reader (interactive, reads real emails), test_real_apply, test_email_apply,",
          "test_career_apply, and tests that call Gemini heavily (free tier limit), including test_chat_api and test_phase5_api (run them by hand)."]
with open("docs/TEST_RESULTS.md", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("saved docs/TEST_RESULTS.md")
