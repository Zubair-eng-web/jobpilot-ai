import os
from fastapi.testclient import TestClient
from app.api.main import app

c = TestClient(app)
pw = os.getenv("APP_PASSWORD")
if pw:
    assert c.post("/api/auth/login", json={"password": pw}).status_code == 200, "login failed"
ok = lambda m: print("[OK]", m)

r = c.get("/api/integrations"); assert r.status_code == 200 and r.json()["database"]["ok"] is True; ok("integrations + database check")
assert c.post("/api/integrations/test/nope").status_code == 404; ok("unknown integration 404")
r = c.get("/api/automation"); assert r.status_code == 200
j = r.json(); assert set(j["flags"]) == {"AUTO_APPLY_ENABLED", "EMAIL_APPLY_ENABLED", "AUTOPILOT_ENABLED", "FOLLOWUP_SEND_ENABLED"}
assert not any(j["flags"].values()), "a submit flag is ON"; ok("automation: all flags off")
r = c.get("/api/analytics"); assert r.status_code == 200
a = r.json(); assert a["totals"]["jobs"] == sum(x["count"] for x in a["score_buckets"]); ok("analytics numbers add up")
assert len(a["per_day"]) == 14; ok("analytics per-day series")
print("\nPhase 7 API checks passed (no external service was called).")
