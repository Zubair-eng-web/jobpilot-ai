from pathlib import Path

p = Path("app/services/github_publish.py")
t = p.read_text(encoding="utf-8")
if '".bak"' in t:
    print("Pehle se laga hai.")
elif '".pem", ".key"}' in t:
    p.write_text(t.replace('".pem", ".key"}', '".pem", ".key", ".bak"}'), encoding="utf-8")
    print("Ho gaya: .bak files ab upload nahi hongi.")
else:
    print("Wo line nahi mili, mujhe batao.")
