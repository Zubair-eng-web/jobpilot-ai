import os
from uuid import uuid4

import requests

from app import config  # .env load
from app.database import session_scope
from app.models import Job

port = os.getenv("CLIP_PORT", "8765")
base = f"http://127.0.0.1:{port}"
url = f"https://example.com/clip-test-job-{uuid4().hex}"

try:
    print("ping:", requests.get(f"{base}/ping", timeout=5).text)

    bad = requests.post(
        f"{base}/add",
        data={"token": "galat", "title": "x", "url": url},
        timeout=10,
    )
    print("galat token ->", bad.status_code)  # 403

    ok = requests.post(
        f"{base}/add",
        data={
            "token": os.getenv("CLIP_TOKEN", ""),
            "title": "Frontend Intern",
            "company": "Clip Test Co",
            "url": url,
            "description": "React, JavaScript, HTML, CSS. Internship. " * 12,
        },
        timeout=90,
    )
    print("sahi token ->", ok.status_code)
    print(ok.text[ok.text.find("<h3>") :][:600])
finally:
    with session_scope() as db:
        db.query(Job).filter(Job.job_url == url).delete()
    print("Test job saaf.")
