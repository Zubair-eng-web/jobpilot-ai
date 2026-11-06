from pathlib import Path

p = Path("app/services/auto_apply.py")
t = p.read_text(encoding="utf-8")
old = 'RESTRICTED_SITES = ("indeed.com", "linkedin.com", "glassdoor.com", "remotive.com")'
new = ('RESTRICTED_SITES = ("indeed.com", "linkedin.com", "glassdoor.com", "remotive.com",\n'
       '                    "rozee.pk", "mustakbil.com", "wellfound.com", "angel.co")')
if "rozee.pk" in t:
    print("Pehle se laga hai.")
elif old in t:
    p.write_text(t.replace(old, new), encoding="utf-8")
    print("Ho gaya: naye platforms par auto-apply block.")
else:
    print("RESTRICTED_SITES wali line alag hai, mujhe batao.")
