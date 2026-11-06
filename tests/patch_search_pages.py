from pathlib import Path

p = Path("app/services/platforms.py")
t = p.read_text(encoding="utf-8")

if "search-page" in t:
    raise SystemExit("Patch pehle se laga hai.")

old = """    if parts.path in ("", "/"):
        return "root-path"
"""
new = old + """    pl = parts.path.lower()
    if pl.rstrip("/") == "/jobs" or "-srch_" in pl:  # search results page, job nahi
        return "search-page"
"""
if old not in t:
    raise SystemExit("Purani line nahi mili, file badal chuki hai. Mujhe batao.")

p.write_text(t.replace(old, new, 1), encoding="utf-8")
print("Patch lag gaya.")
