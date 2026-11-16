import os
from pathlib import Path
from fastapi.testclient import TestClient
from app import config
from app.api.main import app

assert not (config.EMAIL_APPLY_ENABLED or config.AUTO_APPLY_ENABLED), "Apply flags must be OFF"
ok = lambda m: print("[OK]", m)

src = Path("app/mcp_server.py").read_text(encoding="utf-8")
assert src.count('return {"error": LOCKED}') == 4; ok("4 chat real-submit tools are locked")
assert "Approval Center" in Path("app/agent.py").read_text(encoding="utf-8"); ok("agent prompt points to Approval Center")

c = TestClient(app)
pw = os.getenv("APP_PASSWORD")
if pw:
    assert c.post("/api/auth/login", json={"password": pw}).status_code == 200, "login failed"

assert c.post("/api/approvals", json={"action": "followup_send"}).status_code == 400; ok("follow-up: missing fields rejected")
r = c.post("/api/approvals", json={"action": "followup_send", "application_id": 999999,
           "to_email": "a@example.org", "subject": "Hi", "body": "Hello there"})
assert r.status_code == 404; ok("follow-up: unknown application 404")
apps = c.get("/api/applications").json()["applications"]
if apps:
    r = c.post("/api/approvals", json={"action": "followup_send", "application_id": apps[0]["id"],
               "to_email": "stranger@example.org", "subject": "Hi", "body": "Hello there"})
    assert r.status_code == 400, r.text; ok("follow-up: address that was not used at apply is refused")
print("\nPhase 6 follow-up checks passed (nothing sent).")
