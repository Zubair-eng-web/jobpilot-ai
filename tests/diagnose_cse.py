import os

import requests

from app import config  # .env load

key = os.getenv("GOOGLE_CSE_KEY", "")
cx = os.getenv("GOOGLE_CSE_CX", "")

print(
    "KEY: length",
    len(key),
    "| AIza se shuru:",
    key.startswith("AIza"),
    "| space/quote hai:",
    any(c in key for c in ' "\''),
)
print(
    "CX : length",
    len(cx),
    "| 'cx=' hai:",
    "cx=" in cx,
    "| space/quote hai:",
    any(c in cx for c in ' "\''),
)

r = requests.get(
    "https://www.googleapis.com/customsearch/v1",
    params={"key": key.strip(), "cx": cx.strip(), "q": "frontend intern", "num": 3},
    timeout=20,
)
print("\nStatus:", r.status_code)
try:
    err = r.json().get("error", {})
    print("Message:", err.get("message"))
    print("Reason :", [e.get("reason") for e in err.get("errors", [])])
except Exception:
    print(r.text[:300])
