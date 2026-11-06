import os
from app.database import session_scope
from app.models import Resume

print("=== career_apply.py lines 95-125 ===")
lines = open("app/services/career_apply.py", encoding="utf-8").read().splitlines()
for i in range(94, min(125, len(lines))):
    print(str(i + 1) + ": " + lines[i])

print()
print("=== DB Resume rows ===")
with session_scope() as s:
    for r in s.query(Resume).order_by(Resume.id).all():
        txt = r.raw_text or ""
        print("id", r.id, "| file:", r.file_path, "| created:", r.created_at,
              "| chars:", len(txt), "| has [TEMP]:", "[TEMP]" in txt)

print()
print("=== PDF text check ===")
def pdf_text(path):
    try:
        from pypdf import PdfReader
    except Exception:
        try:
            from PyPDF2 import PdfReader
        except Exception:
            PdfReader = None
    if PdfReader:
        return "\n".join((p.extract_text() or "") for p in PdfReader(path).pages)
    import fitz
    return "\n".join(p.get_text() for p in fitz.open(path))

for name in os.listdir("data/uploads"):
    if name.lower().endswith(".pdf"):
        path = os.path.join("data/uploads", name)
        try:
            t = pdf_text(path)
            print(name, "| chars:", len(t), "| has [TEMP]:", "[TEMP]" in t)
            for ln in t.splitlines():
                if "[TEMP]" in ln:
                    print("   ->", ln.strip()[:150])
        except Exception as e:
            print(name, "| read error:", e)
