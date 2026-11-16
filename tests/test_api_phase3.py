import os

os.environ["APP_PASSWORD"] = "test-pass-123"
os.environ.pop("RENDER", None)

from fastapi.testclient import TestClient

from app.api.main import app

c = TestClient(app)
assert c.get("/api/jobs/1").status_code == 401
assert c.post("/api/auth/login", json={"password": "test-pass-123"}).status_code == 200
jobs = c.get("/api/jobs?limit=5").json()["jobs"]
if jobs:
    r = c.get("/api/jobs/" + str(jobs[0]["id"]))
    assert r.status_code == 200, r.text[:200]
    assert "description" in r.json() and "applications" in r.json()
assert c.get("/api/jobs/99999999").status_code == 404
assert c.get("/api/jobs?remote=true&internship=true").status_code == 200
print("phase 3 api OK (job detail, 404, filters)")
