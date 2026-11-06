from pathlib import Path

p = Path("app/services/daily_report.py")
t = p.read_text(encoding="utf-8")
old = ".filter(Job.created_at >= since)"
if "Job.match_score >= 0" in t:
    print("Pehle se laga hai.")
elif old in t:
    p.write_text(t.replace(old, ".filter(Job.created_at >= since, Job.match_score >= 0)"), encoding="utf-8")
    print("Daily report ab alert jobs ko -1% dikhane se bachegi.")
else:
    print("Wo line nahi mili, mujhe batao.")
