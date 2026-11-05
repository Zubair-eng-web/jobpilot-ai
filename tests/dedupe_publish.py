from pathlib import Path

p = Path("app/services/github_publish.py")
text = p.read_text(encoding="utf-8")
marker = "\nimport base64\n"
parts = text.split(marker)
print("Blocks mile:", len(parts) - 1)

if len(parts) > 2:
    Path(str(p) + ".bak").write_text(text, encoding="utf-8")
    p.write_text(parts[0] + marker + parts[1], encoding="utf-8")
    print("Duplicate hata diya. Backup: github_publish.py.bak")
else:
    print("Kuch badalne ki zaroorat nahi.")
