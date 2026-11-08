import re
from pathlib import Path

AGENT_RULES = [
    "- Follow-up email ke liye pehle followups_due, phir draft_followup_email use karo aur draft user ko dikhao.",
    "- send_followup_email pehle dry_run=true se dikhao, dry_run=false sirf user ki clear haan ke baad, aur sirf usi address par jo apply ke waqt use hua tha. Address na ho to draft user ko do, wo khud bheje, phir mark_followup_done chalao.",
    "- Follow-up mein koi cheez apni taraf se mat jodo (interview ki tafseel, naam, dates).",
]

JOB_FN = "\n".join([
    "def followup_reminder_job():",
    '    """Jin applications par follow-up ka waqt hai unki ek baar reminder (draft ya send nahi karta)."""',
    "    try:",
    "        from app.services import followup",
    "",
    '        fresh = followup.remind_due(days=int(os.getenv("FOLLOWUP_DAYS", "7")))',
    "        if fresh:",
    '            lines = [f"- {d[\'job\']} (applied {d[\'applied_on\']})" for d in fresh[:10]]',
    "            notifications.notify(",
    '                "action_needed",',
    '                f"{len(fresh)} applications par follow-up ka waqt",',
    '                "\\n".join(lines) + "\\n\\nChatbot mein likho: follow-up emails dikhao.",',
    "                send_email=True,",
    "            )",
    '            print(f"[scheduler] follow-up reminders: {len(fresh)}")',
    "    except Exception as e:",
    '        print(f"[scheduler] follow-up reminder fail: {e}")',
    "",
    "",
    "",
])
ADD_JOB = "\n".join([
    "    scheduler.add_job(",
    '        followup_reminder_job, "cron",',
    '        hour=int(os.getenv("FOLLOWUP_HOUR", "10")), minute=0, id="followup_reminder",',
    "    )",
    "    return scheduler",
    "",
])


def backup(p):
    Path(str(p) + ".bak").write_text(p.read_text(encoding="utf-8"), encoding="utf-8")


def edit(path, marker, fn, label):
    p = Path(path)
    if not p.exists():
        print(f"{label}: file nahi mili ({path}), skip.")
        return
    t = p.read_text(encoding="utf-8")
    if marker in t:
        print(f"{label}: pehle se laga hai.")
        return
    new = fn(t)
    if new is None:
        print(f"{label}: anchor nahi mila, haath se karna hoga.")
        return
    backup(p)
    p.write_text(new, encoding="utf-8")
    print(f"{label}: ho gaya.")


if not Path("app/services/followup.py").exists():
    raise SystemExit("Pehle app/services/followup.py banao (pichhli command).")

# 1) mcp_server.py
block = Path("tests/step6_tools_block.txt").read_text(encoding="utf-8-sig")
marker = 'if __name__ == "__main__":'
edit("app/mcp_server.py", "followups_due",
     lambda t: t.replace(marker, block + marker, 1) if marker in t else None, "mcp_server.py")


# 2) scheduler.py
def sched(t):
    if "def build_scheduler(blocking=False):" not in t or "    return scheduler\n" not in t:
        return None
    t = t.replace("def build_scheduler(blocking=False):", JOB_FN + "def build_scheduler(blocking=False):", 1)
    return t.replace("    return scheduler\n", ADD_JOB, 1)


edit("app/scheduler.py", "followup_reminder_job", sched, "scheduler.py")


# 3) agent.py
def agent(t):
    m = re.search(r"^- Alert jobs ke links sirf list_alert_jobs.*$", t, re.M)
    if not m:
        return None
    return t[:m.end()] + "\n" + "\n".join(AGENT_RULES) + t[m.end():]


edit("app/agent.py", "followups_due", agent, "agent.py")


# 4) health_check.py: tools 33 -> 37 aur follow-up flag ka check
def health(t):
    if "== 33" not in t:
        return None
    t = t.replace("== 33", "== 37").replace("/33)", "/37)")
    m = re.search(r'^check\("AUTOPILOT_ENABLED band hai".*$', t, re.M)
    line = 'check("FOLLOWUP_SEND_ENABLED band hai", os.getenv("FOLLOWUP_SEND_ENABLED", "false").lower() != "true")'
    return t[:m.end()] + "\n" + line + t[m.end():] if m else t


edit("tests/health_check.py", "FOLLOWUP_SEND_ENABLED", health, "health_check.py")
