import base64
import hashlib
import os
import time
from datetime import datetime

from sqlalchemy import text

from app.database import engine

MANAGED = ["GEMINI_API_KEY", "GITHUB_TOKEN", "SMTP_PASSWORD", "IMAP_PASSWORD"]
TTL = 10
_cache = {"t": 0.0, "data": {}}
_ready = {"ok": False}


def _fernet():
    from cryptography.fernet import Fernet

    seed = os.getenv("SECRETS_KEY") or os.getenv("APP_PASSWORD") or "jobpilot-local-default"
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(seed.encode()).digest()))


def _ensure():
    if _ready["ok"]:
        return
    with engine.begin() as c:
        c.execute(text(
            "CREATE TABLE IF NOT EXISTS app_secrets ("
            "name VARCHAR(100) PRIMARY KEY, value TEXT NOT NULL, updated_at VARCHAR(40))"
        ))
    _ready["ok"] = True


def _load(force=False):
    if not force and time.time() - _cache["t"] < TTL:
        return _cache["data"]
    data = {}
    try:
        _ensure()
        f = _fernet()
        with engine.connect() as c:
            rows = c.execute(text("SELECT name, value FROM app_secrets")).fetchall()
        for name, val in rows:
            try:
                data[name] = f.decrypt(val.encode()).decode()
            except Exception:
                pass
        for k, v in data.items():
            os.environ[k] = v
    except Exception:
        data = _cache["data"]
    _cache["t"] = time.time()
    _cache["data"] = data
    return data


def get_secret(name):
    return _load().get(name)


def apply_to_environ():
    return list(_load(True).keys())


def set_secret(name, value):
    if name not in MANAGED:
        raise ValueError("unknown key name")
    value = (value or "").strip().strip('"').strip("'")
    if len(value) < 8:
        raise ValueError("key bahut chhoti hai")
    token = _fernet().encrypt(value.encode()).decode()
    _ensure()
    with engine.begin() as c:
        c.execute(text("DELETE FROM app_secrets WHERE name = :n"), {"n": name})
        c.execute(
            text("INSERT INTO app_secrets (name, value, updated_at) VALUES (:n, :v, :t)"),
            {"n": name, "v": token, "t": datetime.utcnow().isoformat()},
        )
    os.environ[name] = value
    _load(True)


def delete_secret(name):
    if name not in MANAGED:
        raise ValueError("unknown key name")
    _ensure()
    with engine.begin() as c:
        c.execute(text("DELETE FROM app_secrets WHERE name = :n"), {"n": name})
    try:
        from dotenv import dotenv_values

        old = dotenv_values().get(name)
    except Exception:
        old = None
    if old:
        os.environ[name] = old
    else:
        os.environ.pop(name, None)
    _load(True)


def _mask(v):
    return "..." + v[-4:] if v and len(v) >= 8 else ""


def status(name):
    data = _load()
    if name in data:
        return {"source": "saved online (encrypted)", "masked": _mask(data[name])}
    v = os.getenv(name, "")
    if v:
        return {"source": ".env / hosting env", "masked": _mask(v)}
    return {"source": "MISSING", "masked": ""}
