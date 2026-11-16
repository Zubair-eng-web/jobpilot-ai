import hashlib
import hmac
import os
import time

from fastapi import HTTPException, Request

COOKIE = "jp_session"
TTL = 60 * 60 * 12
MAX_FAILS = 5
WINDOW = 300
_fails = {}


def _secret():
    return (os.getenv("SECRETS_KEY") or os.getenv("APP_PASSWORD") or "").encode()


def make_token():
    exp = str(int(time.time()) + TTL)
    sig = hmac.new(_secret(), exp.encode(), hashlib.sha256).hexdigest()
    return exp + "." + sig


def verify_token(token):
    try:
        exp, sig = token.split(".", 1)
        good = hmac.new(_secret(), exp.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(sig, good) and int(exp) > time.time()
    except Exception:
        return False


def require_user(request: Request):
    if not os.getenv("APP_PASSWORD"):
        if os.getenv("RENDER"):
            raise HTTPException(503, "APP_PASSWORD is not set on this server")
        return "local"
    token = request.cookies.get(COOKIE, "")
    if not token or not verify_token(token):
        raise HTTPException(401, "Not logged in")
    return "user"


def _ip(request):
    return request.client.host if request.client else "unknown"


def check_rate_limit(request):
    now = time.time()
    hits = [t for t in _fails.get(_ip(request), []) if now - t < WINDOW]
    _fails[_ip(request)] = hits
    if len(hits) >= MAX_FAILS:
        raise HTTPException(429, "Too many failed attempts. Try again in a few minutes.")


def record_fail(request):
    _fails.setdefault(_ip(request), []).append(time.time())


def clear_fails(request):
    _fails.pop(_ip(request), None)
