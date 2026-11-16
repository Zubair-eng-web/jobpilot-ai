import os
from fastapi.testclient import TestClient
from sqlalchemy import text
from app import config
from app.api.main import app
from app.database import engine

assert not (config.EMAIL_APPLY_ENABLED or config.AUTO_APPLY_ENABLED), "Apply flags must be OFF for this test"
c = TestClient(app)
pw = os.getenv("APP_PASSWORD")
if pw:
    assert c.post("/api/auth/login", json={"password": pw}).status_code == 200, "login failed"

def ok(m):
    print("[OK]", m)

created = []
def prepare(job_id):
    r = c.post("/api/approvals", json={"action": "email_apply", "job_id": job_id, "to_email": "approval-test@example.org"})
    if r.status_code == 200:
        created.append(r.json()["id"])
        return r.json()
    return None

try:
    f = c.get("/api/approvals/flags").json()
    assert f["email_apply_enabled"] is False and f["auto_apply_enabled"] is False; ok("flags are off")
    jobs = c.get("/api/jobs?limit=100").json()["jobs"]
    first = None
    for j in jobs:
        first = prepare(j["id"])
        if first:
            jid = j["id"]
            break
    assert first, "no job could be prepared"
    assert first["status"] == "pending" and first["payload"]["to_email"] == "approval-test@example.org"; ok("approval prepared (nothing sent)")
    assert c.post("/api/approvals", json={"action": "email_apply", "job_id": jid, "to_email": "approval-test@example.org"}).status_code == 409; ok("duplicate pending blocked")
    assert c.post(f"/api/approvals/{first['id']}/approve").status_code == 403; ok("approve refused while flag is off")
    assert c.post(f"/api/approvals/{first['id']}/reject").status_code == 200; ok("reject works")
    assert c.post(f"/api/approvals/{first['id']}/approve").status_code == 409; ok("rejected token cannot be used")
    assert c.post("/api/approvals/nope/approve").status_code == 404; ok("unknown token 404")
    assert c.post("/api/approvals", json={"action": "hack", "job_id": 1}).status_code == 400; ok("unknown action rejected")
    assert c.post("/api/approvals", json={"action": "email_apply", "job_id": 999999}).status_code == 404; ok("unknown job 404")
    second = prepare(jid)
    assert second, "could not prepare second approval"
    with engine.begin() as conn:
        conn.execute(text("UPDATE approvals SET expires_at='2000-01-01T00:00:00.000000Z' WHERE id=:i"), {"i": second["id"]})
    assert c.post(f"/api/approvals/{second['id']}/approve").status_code == 410; ok("expired token refused")
    ev = {x["event"] for x in c.get("/api/audit?limit=100").json()["items"]}
    assert {"created", "blocked_flag_off", "rejected", "expired"} <= ev; ok("audit log recorded events")
finally:
    with engine.begin() as conn:
        for i in created:
            conn.execute(text("DELETE FROM audit_log WHERE approval_id=:i"), {"i": i})
            conn.execute(text("DELETE FROM approvals WHERE id=:i"), {"i": i})
    print("[OK] test data cleaned")
