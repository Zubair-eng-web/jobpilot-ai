import json
import shutil

PATH = "data/profile.json"
SKIP = {"custom_answers"}
BOOLS = {"willing_to_relocate", "remote_ok"}

shutil.copy(PATH, PATH + ".bak")
with open(PATH, encoding="utf-8") as f:
    p = json.load(f)

print("Sirf khali fields poochi jayengi. Skip karne ke liye Enter dabao.")
print("Kisi bhi waqt band karne ke liye Ctrl+C (ab tak ka kaam save nahi hoga).\n")
changed = 0
for k, v in list(p.items()):
    if k in SKIP:
        continue
    sv = str(v).strip().lower()
    if not (v is None or sv in ("", "none", "[]") or "todo" in sv or "[temp]" in sv):
        continue
    hint = " (yes/no)" if k in BOOLS else ""
    if k == "languages":
        hint = " (comma se alag, jaise English, Urdu)"
    ans = input(k + hint + ": ").strip()
    if not ans:
        continue
    if k in BOOLS:
        p[k] = ans.lower() in ("yes", "y", "true", "1", "haan")
    elif k == "languages" or isinstance(v, list):
        p[k] = [x.strip() for x in ans.split(",") if x.strip()]
    else:
        p[k] = ans
    changed += 1

with open(PATH, "w", encoding="utf-8") as f:
    json.dump(p, f, indent=2, ensure_ascii=False)
print("\nSaved. Badli hui fields:", changed, "| backup: data/profile.json.bak")
