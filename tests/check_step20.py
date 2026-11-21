"""Step 20 check (read-only). Does not print personal values."""
import json, pathlib, re, zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLACEHOLDER = re.compile(r"todo|\[temp\]|your_|example\.com|xxx|lorem|changeme|<.*>", re.I)

def walk(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        if not obj:
            yield path, obj
        for i, v in enumerate(obj):
            yield from walk(v, f"{path}[{i}]")
    else:
        yield path, obj

prof = ROOT / "data" / "profile.json"
bad, total = [], 0
try:
    data = json.loads(prof.read_text(encoding="utf-8"))
    for path, val in walk(data):
        total += 1
        if val in ("", None, [], {}) or (isinstance(val, str) and PLACEHOLDER.search(val)):
            bad.append(path)
    print(f"profile.json: {total} fields, {len(bad)} empty/placeholder")
    for b in bad:
        print("   needs real value:", b)
    print("   top-level keys:", ", ".join(data.keys()) if isinstance(data, dict) else "(not a dict)")
except Exception as e:
    print("profile.json problem:", e)

print("\nResume files:")
found = False
for base in [ROOT / "data"]:
    for f in base.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in {".pdf", ".docx", ".txt"}:
            continue
        low = str(f).lower()
        if "generated" in low:
            continue
        found = True
        text = ""
        try:
            if f.suffix.lower() == ".docx":
                text = zipfile.ZipFile(f).read("word/document.xml").decode("utf-8", "ignore")
            elif f.suffix.lower() == ".txt":
                text = f.read_text(encoding="utf-8", errors="ignore")
            else:
                try:
                    from pypdf import PdfReader
                    text = "\n".join((p.extract_text() or "") for p in PdfReader(str(f)).pages)
                except Exception:
                    print(f"   [?]  {f.relative_to(ROOT)} (PDF could not be read here)")
                    continue
        except Exception as e:
            print(f"   [?]  {f.relative_to(ROOT)} ({e})")
            continue
        flag = "[TEMP]" in text
        print(("   [HAS [TEMP]] " if flag else "   [clean]      ") + str(f.relative_to(ROOT)))
if not found:
    print("   no resume file found under data/")
