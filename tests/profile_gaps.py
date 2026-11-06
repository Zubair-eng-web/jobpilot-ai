import json
import os

from app.database import session_scope
from app.models import Resume

print("=== profile.json: khali ya placeholder fields (values print nahi hoti) ===")
with open("data/profile.json", encoding="utf-8") as f:
    p = json.load(f)
empty = []
for k, v in p.items():
    if k == "custom_answers":
        print("custom_answers entries:", len(v) if hasattr(v, "__len__") else v)
        continue
    sv = str(v).strip().lower()
    if v is None or sv in ("", "none", "[]", "{}") or "todo" in sv or "[temp]" in sv or "xxx" in sv:
        empty.append(k)
print("Khali:", empty if empty else "koi nahi")
print("Bhari hui:", [k for k in p if k not in empty and k != "custom_answers"])

print()
print("=== [TEMP] line kahan hai ===")
found = False
with session_scope() as s:
    for r in s.query(Resume).all():
        for i, line in enumerate((r.raw_text or "").splitlines()):
            if "[TEMP]" in line:
                print("DB Resume id", r.id, "line", i + 1, ":", line.strip()[:150])
                found = True
for root in ("data", "app"):
    for dp, dn, fn in os.walk(root):
        if "repos" in dp or "generated" in dp:
            continue
        for name in fn:
            if name.endswith((".json", ".txt", ".md", ".py")):
                path = os.path.join(dp, name)
                try:
                    for i, line in enumerate(open(path, encoding="utf-8", errors="ignore")):
                        if "[TEMP]" in line and not path.endswith("profile_gaps.py"):
                            print(path, "line", i + 1, ":", line.strip()[:150])
                            found = True
                except Exception:
                    pass
if not found:
    print("[TEMP] kahin nahi mili (DB aur text files me).")
print("Uploaded resume files:", os.listdir("data/uploads") if os.path.isdir("data/uploads") else "no folder")
