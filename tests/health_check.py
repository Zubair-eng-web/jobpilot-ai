import asyncio
import os

from app import config
from app.database import init_db, session_scope
from app.models import Job, Resume

failed = 0


def check(name, ok, detail=""):
    global failed
    if not ok:
        failed += 1
    print(f"[{'OK' if ok else 'FAIL'}] {name} {detail}")


# 1. .env keys (sirf SET/MISSING dikhata hai, values nahi)
for key in [
    "GEMINI_API_KEY",
    "GEMINI_MODEL",
    "SMTP_USER",
    "SMTP_PASSWORD",
    "IMAP_HOST",
    "IMAP_USER",
    "IMAP_PASSWORD",
]:
    check(f".env {key}", bool(os.getenv(key)))

# 2. Database
init_db()
with session_scope() as db:
    resumes, jobs = db.query(Resume).count(), db.query(Job).count()
check("Database resume", resumes > 0, f"({resumes} resume)")
check("Database jobs", jobs > 0, f"({jobs} jobs)")

# 3. Gemini
try:
    from app.llm import generate_text

    reply = generate_text("Reply with the single word OK")
    check("Gemini", bool(reply), f"-> {reply[:20]}")
except Exception as e:
    check("Gemini", False, str(e)[:80])

# 4. Auto-apply safety
from app.services.auto_apply import is_restricted, run_auto_apply

check("AUTO_APPLY_ENABLED band hai", config.AUTO_APPLY_ENABLED is False)
if not config.AUTO_APPLY_ENABLED:
    res = run_auto_apply(dry_run=False)
    check("Real apply blocked", "error" in res)
check("Indeed guard", is_restricted("https://pk.indeed.com/viewjob?jk=1"))
check("EMAIL_APPLY_ENABLED band hai", config.EMAIL_APPLY_ENABLED is False)
check("AUTOPILOT_ENABLED band hai", config.AUTOPILOT_ENABLED is False)
check("FOLLOWUP_SEND_ENABLED band hai", os.getenv("FOLLOWUP_SEND_ENABLED", "false").lower() != "true")

# 5. MCP tools (ye aakhir mein, kyunki ye print ko stderr par bhej deta hai)
from app.mcp_server import mcp

tools = asyncio.run(mcp.list_tools())
names = [t.name for t in tools]
check("MCP tools", len(tools) == 43, f"({len(tools)}/43)")
check("add_job tool", "add_job" in names)
check("apply_job_by_email tool", "apply_job_by_email" in names)
check("queue_career_apply tool", "queue_career_apply" in names)
check("requeue_needs_user_applications tool", "requeue_needs_user_applications" in names)
check("discover_jobs tool", "discover_jobs" in names)

print("\nSab theek hai!" if failed == 0 else f"\n{failed} cheezein FAIL hain.")

