import os
from fastapi.testclient import TestClient
from app.api.main import app

c = TestClient(app)
pw = os.getenv("APP_PASSWORD")
if pw:
    assert c.post("/api/auth/login", json={"password": pw}).status_code == 200, "login failed"

def ok(name):
    print("[OK]", name)

r = c.get("/api/resume"); assert r.status_code == 200, r.text; ok("resume get")
r = c.get("/api/documents"); assert r.status_code == 200, r.text; ok("documents list")
assert c.get("/api/documents/file", params={"path": "../.env"}).status_code in (400, 404); ok("path traversal blocked")
assert c.get("/api/documents/file", params={"path": "jobpilot.db"}).status_code == 404; ok("non-document blocked")
assert c.post("/api/resume/upload", params={"filename": "x.txt"}, content=b"hello").status_code == 400; ok("bad extension rejected")
assert c.post("/api/resume/upload", params={"filename": "x.pdf"}, content=b"not a pdf").status_code == 400; ok("fake pdf rejected")
assert c.post("/api/documents/generate/999999").status_code == 404; ok("generate: unknown job 404")
assert c.post("/api/interviews/prep/999999").status_code == 404; ok("prep: unknown job 404")
r = c.get("/api/followups"); assert r.status_code == 200, r.text; ok("followups list")
print("\nAll Phase 5 API checks passed (Gemini was not called).")
