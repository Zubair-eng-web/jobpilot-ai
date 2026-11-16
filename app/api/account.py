import json
import os
import re
import time
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app import config
from app.api import auth
from app.api.career import jsonable

router = APIRouter(prefix="/api", dependencies=[Depends(auth.require_user)])
PROFILE = Path(config.DATA_DIR) / "profile.json"
MAX_PROFILE = 50000
KEY_NAMES = ("GEMINI_API_KEY", "GITHUB_TOKEN", "SMTP_PASSWORD", "IMAP_PASSWORD")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}$")
_last_save = {"t": 0.0}


# ---------- Profile ----------
def _read_profile():
    from app.services import profile as P

    try:
        data = P.load_profile()
    except Exception:
        data = {}
    try:
        missing = list(P.missing_fields())
    except Exception:
        missing = []
    return {"exists": PROFILE.exists(), "profile": jsonable(data or {}), "missing": jsonable(missing)}


def _check(v, depth=0):
    if depth > 6:
        raise HTTPException(400, "Profile is nested too deeply")
    if isinstance(v, dict):
        for k, x in v.items():
            if not isinstance(k, str) or len(k) > 100:
                raise HTTPException(400, "Invalid key in profile")
            _check(x, depth + 1)
    elif isinstance(v, list):
        if len(v) > 200:
            raise HTTPException(400, "A list in the profile is too long")
        for x in v:
            _check(x, depth + 1)
    elif isinstance(v, str):
        if len(v) > 5000:
            raise HTTPException(400, "A text value in the profile is too long")
    elif v is not None and not isinstance(v, (bool, int, float)):
        raise HTTPException(400, "Unsupported value in profile")


@router.get("/profile")
def get_profile():
    return _read_profile()


@router.post("/profile/template")
def make_template():
    if not PROFILE.exists():
        from app.services import profile as P

        try:
            P.create_template()
        except Exception as e:
            raise HTTPException(500, "Could not create template: " + str(e)[:160])
    return _read_profile()


@router.put("/profile")
async def save_profile(request: Request):
    raw = await request.body()
    if len(raw) > MAX_PROFILE:
        raise HTTPException(413, "Profile is larger than 50 KB")
    try:
        data = json.loads(raw)
    except Exception:
        raise HTTPException(400, "Not valid JSON")
    if not isinstance(data, dict):
        raise HTTPException(400, "Profile must be a JSON object")
    _check(data)
    PROFILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = PROFILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, PROFILE)
    return _read_profile()


# ---------- Settings: key panel ----------
class KeyBody(BaseModel):
    value: str = Field(min_length=1, max_length=500)


def _store():
    from app.services import secrets_store as S

    return S


@router.get("/settings/keys")
def key_status():
    S = _store()
    items = []
    for n in KEY_NAMES:
        try:
            st = S.status(n)
            src = st.get("source") if isinstance(st, dict) else str(st)
        except Exception:
            src = "unknown"
        items.append({"name": n, "source": src})
    return {"panel_enabled": bool(os.getenv("APP_PASSWORD")), "items": items}


@router.post("/settings/keys/{name}")
def save_key(name: str, body: KeyBody):
    if name not in KEY_NAMES:
        raise HTTPException(400, "Unknown key name")
    if not os.getenv("APP_PASSWORD"):
        raise HTTPException(403, "Set APP_PASSWORD in .env first. The key panel is only enabled behind a login.")
    if not os.getenv("SECRETS_KEY"):
        raise HTTPException(403, "Set SECRETS_KEY in .env first, otherwise saved keys use a weak default.")
    value = body.value.strip()
    if len(value) < 8 or re.search(r"\s", value):
        raise HTTPException(400, "That does not look like a key")
    if time.time() - _last_save["t"] < 5:
        raise HTTPException(429, "Wait a few seconds before saving again")
    _last_save["t"] = time.time()
    if name == "GEMINI_API_KEY":
        try:
            from google import genai

            genai.Client(api_key=value).models.generate_content(model=config.GEMINI_MODEL, contents="Reply with OK")
        except Exception as e:
            raise HTTPException(400, "Gemini rejected this key (" + type(e).__name__ + "). Nothing was saved.")
    S = _store()
    try:
        S.set_secret(name, value)
        try:
            S.apply_to_environ()
        except Exception:
            pass
    except Exception as e:
        raise HTTPException(500, "Could not save: " + type(e).__name__)
    from app.api.approvals import _audit

    _audit("key_saved", None, name)
    return {"ok": True, "tested": name == "GEMINI_API_KEY"}


@router.delete("/settings/keys/{name}")
def remove_key(name: str):
    if name not in KEY_NAMES:
        raise HTTPException(400, "Unknown key name")
    try:
        _store().delete_secret(name)
    except Exception as e:
        raise HTTPException(500, "Could not remove: " + type(e).__name__)
    from app.api.approvals import _audit

    _audit("key_removed", None, name)
    return {"ok": True}


# ---------- GitHub (read-only) ----------
def _repo(repo):
    if not REPO_RE.match(repo or ""):
        raise HTTPException(400, "Repo must look like owner/repo")
    return repo


def _gh(fn, *args):
    try:
        return {"result": jsonable(fn(*args))}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, "GitHub task failed: " + type(e).__name__ + ": " + str(e)[:160])


@router.get("/github/trending")
def gh_trending(days: int = 7):
    from app.services import github_digest

    return _gh(github_digest.trending_ai, max(1, min(days, 60)))


@router.get("/github/discover")
def gh_discover(days: int = 30):
    from app.services import github_discovery

    return _gh(github_discovery.discover_ai_repos, max(1, min(days, 90)))


@router.get("/github/downloaded")
def gh_downloaded():
    from app.services import github_download

    return _gh(github_download.list_downloaded)


@router.get("/github/my-repos")
def gh_my_repos():
    from app.services import github_private

    return _gh(github_private.list_my_repos, True)


@router.post("/github/summary")
def gh_summary(repo: str):
    from app.services import github_summary

    return _gh(github_summary.summarize_repo, _repo(repo))


@router.post("/github/download")
def gh_download(repo: str):
    from app.services import github_download

    return _gh(github_download.download_repo, _repo(repo), False)


@router.post("/github/scan")
def gh_scan(repo: str, use_ai: bool = False):
    from app.services import github_bugscan

    return _gh(github_bugscan.scan_repo, _repo(repo), use_ai)
