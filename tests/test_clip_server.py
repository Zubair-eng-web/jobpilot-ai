import os

import requests

from app import config  # .env load
from app.database import session_scope
from app.models import Job

port = os.getenv("CLIP_PORT", "8765")
base = f"http://127.0.0.1:{port}"
URL = "https://example.com/clip-test-job"

print("ping:", requests.get(f"{base}/ping", timeout=5).text)

bad = requests.post(f"{base}/add", data={"token": "galat", "title": "x", "url": URL}, timeout=10)
print("galat token ->", bad.status_code)

ok = requests.post(
    f"{base}/add",
    data={
        "token": os.getenv("CLIP_TOKEN"),
        "title": "Frontend Intern",
        "company": "Clip Test Co",
        "url": URL,
        "description": "React, JavaScript, HTML, CSS. Internship. " * 12,
    },
    timeout=90,
)
print("sahi token ->", ok.status_code)
print(ok.text[ok.text.find("<h3>"):][:600])

with session_scope() as db:
    db.query(Job).filter(Job.job_url == URL).delete()
print("Test job saaf.")
