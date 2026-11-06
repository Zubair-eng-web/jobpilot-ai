import re
from pathlib import Path

SAFE_LINK = "\n".join([
    "",
    "",
    "def safe_link(url):",
    '    """Tracking codes ke bina saaf link (Glassdoor/Indeed). Baaki links ka query hata deta hai."""',
    "    p = urlsplit(url or '')",
    "    key = job_key(url)",
    "    if key and key[0] == 'glassdoor':",
    "        return 'https://www.glassdoor.com/job-listing/j?jl=' + key[1]",
    "    if key and key[0] == 'indeed':",
    "        return f'https://{p.hostname}/viewjob?jk=' + key[1]",
    "    return urlunsplit((p.scheme, p.netloc, p.path, '', ''))",
    "",
])

RESTRICTED_NEW = "\n".join([
    "    if any(site in url for site in RESTRICTED_SITES):",
    "        return True",
    "    try:  # alert platforms (platforms.json) sirf discovery hain, apply nahi",
    "        from app.services.platforms import load_platforms",
    "",
    '        return any(d in url for cfg in load_platforms().values() for d in cfg["link_domains"])',
    "    except Exception:",
    "        return False",
    "",
])

AGENT_RULES = [
    "- Platform alert emails se jobs ke liye alert_reader_run use karo: pehle dry_run=true, user ko titles dikhao, dry_run=false (save aur email) sirf user ki clear haan ke baad.",
    "- Alert jobs ka asli score nahi hota (sirf rough relevance). Asli score ke liye user job ke asli page par Chrome button dabaye. In platforms ki jobs par tum apply nahi karoge, user khud karega.",
    "- Alert jobs ke links sirf list_alert_jobs se do. Links apni taraf se mat banao, aur tracking wale lambe links mat maango.",
]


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


# 1) platforms.py: safe_link
edit("app/services/platforms.py", "def safe_link",
     lambda t: t.rstrip("\n") + "\n" + SAFE_LINK, "platforms.py")

# 2) alert_reader.py: result mein titles
edit("app/services/alert_reader.py", '"titles"',
     lambda t: t.replace(
         '"text": text, "saved": False, "notified": False}',
         '"text": text, "saved": False, "notified": False,\n'
         "              \"titles\": [f\"{j['site']}: {j['title'][:90]}\" for j in new]}", 1)
     if '"text": text, "saved": False, "notified": False}' in t else None, "alert_reader.py")

# 3) auto_apply.py: alert platforms par apply block
edit("app/services/auto_apply.py", "load_platforms",
     lambda t: t.replace("    return any(site in url for site in RESTRICTED_SITES)\n", RESTRICTED_NEW, 1)
     if "    return any(site in url for site in RESTRICTED_SITES)\n" in t else None, "auto_apply.py")

# 4) mcp_server.py: 4 naye tools
block = Path("tests/step4_tools_block.txt").read_text(encoding="utf-8-sig")
marker = 'if __name__ == "__main__":'
edit("app/mcp_server.py", "alert_reader_run",
     lambda t: t.replace(marker, block + marker, 1) if marker in t else None, "mcp_server.py")

# 5) scheduler.py: roz alert reader
JOB_FN = "\n".join([
    "def alert_reader_job():",
    '    """Roz platforms ki alert emails se nayi relevant jobs (sirf agar IMAP set ho)."""',
    '    if not os.getenv("IMAP_USER"):',
    "        return",
    "    try:",
    "        from app.services import alert_reader",
    "",
    "        res = alert_reader.run_alert_reader(since_days=3, dry_run=False)",
    '        print(f"[scheduler] alerts: new={res[\'new\']} saved={res[\'saved\']} notified={res[\'notified\']}")',
    "    except Exception as e:",
    '        print(f"[scheduler] alert reader fail: {e}")',
    "",
    "",
    "",
])
ADD_JOB = "\n".join([
    "    scheduler.add_job(",
    '        alert_reader_job, "cron",',
    '        hour=int(os.getenv("ALERT_HOUR", "7")), minute=30, id="alert_reader",',
    "    )",
    "    return scheduler",
    "",
])


def sched(t):
    if "def build_scheduler(blocking=False):" not in t or "    return scheduler\n" not in t:
        return None
    t = t.replace("def build_scheduler(blocking=False):", JOB_FN + "def build_scheduler(blocking=False):", 1)
    return t.replace("    return scheduler\n", ADD_JOB, 1)


edit("app/scheduler.py", "alert_reader_job", sched, "scheduler.py")

# 6) health_check.py: tools 29 -> 33
edit("tests/health_check.py", "== 33",
     lambda t: t.replace("== 29", "== 33").replace("/29)", "/33)") if "== 29" in t else None, "health_check.py")


# 7) agent.py: rules
def agent(t):
    m = re.search(r"^- github_send_digest pehle.*$", t, re.M)
    if not m:
        return None
    return t[:m.end()] + "\n" + "\n".join(AGENT_RULES) + t[m.end():]


edit("app/agent.py", "alert_reader_run", agent, "agent.py")
