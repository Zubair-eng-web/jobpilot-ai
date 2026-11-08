from pathlib import Path

p = Path("README.md")
t = p.read_text(encoding="utf-8")

if "16. Follow-up emails" in t:
    raise SystemExit("README pehle se update hai.")

missing = []


def sub(text, old, new, label):
    if old not in text:
        missing.append(label)
        return text
    return text.replace(old, new, 1)


t = sub(t, "**33 MCP tools**", "**37 MCP tools**", "tools ginti")

lines = t.split("\n")
for i, line in enumerate(lines):
    if line.startswith("| Extras |"):
        lines.insert(i + 1, "| Follow-ups | Daily reminder after 7 days with no reply, email drafts from real facts, safe send |")
        break
else:
    missing.append("Extras row")
t = "\n".join(lines)

t = sub(t, "- Follow-up email generator\n", "", "to-do item")
t = sub(
    t,
    "15. Platform registry and alert-email reader (junk-link filter, duplicate job IDs, location filter, daily scheduler, chat tools)",
    "15. Platform registry and alert-email reader (junk-link filter, duplicate job IDs, location filter, daily scheduler, chat tools)\n"
    "16. Follow-up emails (daily reminder, drafts from real facts only, send only to the address used when applying)",
    "steps log",
)
t = sub(
    t,
    "- Downloaded GitHub code is read only, never run.",
    "- Follow-up emails are sent only to the address used when applying (`FOLLOWUP_SEND_ENABLED` is off by default); otherwise you get a draft and send it yourself.\n"
    "- Downloaded GitHub code is read only, never run.",
    "safety rule",
)
t = sub(t, "`MATCH_THRESHOLD`, `MAX_APPLICATIONS_PER_DAY`.",
        "`MATCH_THRESHOLD`, `MAX_APPLICATIONS_PER_DAY`, `FOLLOWUP_SEND_ENABLED=false`.", "env names")

p.write_text(t, encoding="utf-8")
print("README update ho gayi.")
if missing:
    print("In jagah ka anchor nahi mila (haath se add karna):", ", ".join(missing))
