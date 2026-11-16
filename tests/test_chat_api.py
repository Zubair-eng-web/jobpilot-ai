import os
from fastapi.testclient import TestClient
from app.api.main import app

c = TestClient(app)
pw = os.getenv("APP_PASSWORD")
if pw:
    assert c.post("/api/auth/login", json={"password": pw}).status_code == 200, "login failed"

r = c.post("/api/chat/conversations"); assert r.status_code == 200, r.text
cid = r.json()["id"]
try:
    assert any(x["id"] == cid for x in c.get("/api/chat/conversations").json()["items"]), "not listed"
    assert c.get(f"/api/chat/conversations/{cid}/messages").json()["items"] == [], "should be empty"
    assert c.get("/api/chat/conversations/nope/messages").status_code == 404
    assert c.post(f"/api/chat/conversations/{cid}/stream", json={"message": ""}).status_code == 422
    print("[OK] chat api")
finally:
    assert c.delete(f"/api/chat/conversations/{cid}").status_code == 200
    print("[OK] test data cleaned")
