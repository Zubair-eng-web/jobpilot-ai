import os
from fastapi.testclient import TestClient
from app.api.main import app

c = TestClient(app)
pw = os.getenv("APP_PASSWORD")
if pw:
    assert c.post("/api/auth/login", json={"password": pw}).status_code == 200, "login failed"
ok = lambda m: print("[OK]", m)

r = c.get("/api/profile"); assert r.status_code == 200 and "profile" in r.json(); ok("profile get")
assert c.put("/api/profile", content=b"[1,2]").status_code == 400; ok("profile: non-object rejected")
assert c.put("/api/profile", content=b"{bad json").status_code == 400; ok("profile: bad JSON rejected")
assert c.put("/api/profile", content=b"x" * 60000).status_code == 413; ok("profile: oversize rejected")

r = c.get("/api/settings/keys"); assert r.status_code == 200
body = r.text
assert len(r.json()["items"]) == 4
for n in ("GEMINI_API_KEY", "GITHUB_TOKEN", "SMTP_PASSWORD", "IMAP_PASSWORD"):
    v = os.getenv(n) or ""
    if len(v) >= 8:
        assert v not in body, n + " value leaked"
ok("key status never returns a key value")
assert c.post("/api/settings/keys/NOPE", json={"value": "abcdefgh1234"}).status_code == 400; ok("unknown key name rejected")
assert c.post("/api/settings/keys/GEMINI_API_KEY", json={"value": "short"}).status_code in (400, 403); ok("short key not saved")
assert c.delete("/api/settings/keys/NOPE").status_code == 400; ok("remove: unknown name rejected")

assert c.post("/api/github/summary", params={"repo": "../../etc"}).status_code == 400; ok("github: bad repo name rejected")
assert c.post("/api/github/scan", params={"repo": "a b/c"}).status_code == 400; ok("github scan: bad repo rejected")
assert c.get("/api/github/downloaded").status_code == 200; ok("github downloaded list")
print("\nPhase 8 API checks passed (no key saved, no external call).")
