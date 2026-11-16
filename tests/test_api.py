import os

os.environ["APP_PASSWORD"] = "test-pass-123"
os.environ.pop("RENDER", None)

from fastapi.testclient import TestClient

from app.api.main import app

c = TestClient(app)
assert c.get("/api/ping").json() == {"status": "ok"}
assert c.get("/api/dashboard").status_code == 401
assert c.post("/api/auth/login", json={"password": "wrong"}).status_code == 401
assert c.post("/api/auth/login", json={"password": "test-pass-123"}).status_code == 200
for path in ["/api/auth/me", "/api/health", "/api/dashboard", "/api/jobs?remote=true",
             "/api/applications", "/api/notifications"]:
    r = c.get(path)
    assert r.status_code == 200, path + " -> " + str(r.status_code) + " " + r.text[:200]
h = c.get("/api/health").json()
assert h["database"] == "ok", h
assert h["flags"]["AUTOPILOT_ENABLED"] is False
d = c.get("/api/dashboard").json()
print("dashboard:", {k: d[k] for k in ("jobs_total", "applications_total", "avg_match_score")})
print("health:", {k: h[k] for k in ("database", "gemini", "smtp", "imap", "github")})
print("api OK (read-only endpoints, login, cookie auth)")
