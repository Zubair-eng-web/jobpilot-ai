import io
import os
import re
import shutil
import stat
import zipfile

import requests

API = "https://api.github.com"
REPO_RE = re.compile(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")
BASE = os.path.join("data", "repos")
MAX_KB = 50000
MAX_ZIP = 50 * 1024 * 1024
MAX_TOTAL = 200 * 1024 * 1024
MAX_FILES = 5000


def _token():
    try:
        from app.services.secrets_store import get_secret

        v = get_secret("GITHUB_TOKEN")
        if v:
            return v
    except Exception:
        pass
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except Exception:
        pass
    return os.getenv("GITHUB_TOKEN", "")


def _headers(tok):
    return {"Authorization": "Bearer " + tok, "Accept": "application/vnd.github+json"}


def _http_error(code):
    if code in (401, 403):
        return "Token rejected or lacks permission (needs read access to contents)"
    if code == 404:
        return "Repo not found, or the token has no access to it"
    return "GitHub HTTP " + str(code)


def list_my_repos(private_only=True, limit=30):
    tok = _token()
    if not tok:
        return {"ok": False, "error": "GITHUB_TOKEN missing"}
    try:
        r = requests.get(API + "/user/repos", headers=_headers(tok), timeout=20,
                         params={"per_page": 100, "sort": "updated", "affiliation": "owner"})
    except requests.RequestException as e:
        return {"ok": False, "error": str(e)[:120]}
    if r.status_code != 200:
        return {"ok": False, "error": _http_error(r.status_code)}
    rows = []
    for d in r.json():
        if private_only and not d.get("private"):
            continue
        rows.append({"repo": d.get("full_name"), "private": d.get("private"),
                     "size_kb": d.get("size"), "language": d.get("language"),
                     "updated": str(d.get("updated_at", ""))[:10]})
    return {"ok": True, "count": len(rows[:limit]), "repos": rows[:limit]}


def _safe_extract(data, dest):
    zf = zipfile.ZipFile(io.BytesIO(data))
    infos = zf.infolist()
    if len(infos) > MAX_FILES:
        raise ValueError("Too many files in zip")
    if sum(i.file_size for i in infos) > MAX_TOTAL:
        raise ValueError("Extracted size too large")
    os.makedirs(dest, exist_ok=True)
    root = os.path.realpath(dest)
    files = 0
    skipped = 0
    for info in infos:
        name = info.filename.replace("\\", "/")
        parts = name.split("/")[1:]
        if not parts or name.endswith("/"):
            continue
        mode = (info.external_attr >> 16) & 0o170000
        bad = (
            ".." in parts
            or name.startswith("/")
            or ":" in parts[0]
            or mode == stat.S_IFLNK
            or parts[-1].lower().startswith(".env")
        )
        if bad:
            skipped += 1
            continue
        target = os.path.realpath(os.path.join(root, *parts))
        if not target.startswith(root + os.sep):
            skipped += 1
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with zf.open(info) as src, open(target, "wb") as out:
            shutil.copyfileobj(src, out)
        files += 1
    return {"files": files, "skipped": skipped}


def download_repo(repo, confirm=False):
    repo = (repo or "").strip()
    if not REPO_RE.match(repo):
        return {"ok": False, "error": "repo must look like owner/repo"}
    tok = _token()
    if not tok:
        return {"ok": False, "error": "GITHUB_TOKEN missing"}
    try:
        r = requests.get(API + "/repos/" + repo, headers=_headers(tok), timeout=20)
    except requests.RequestException as e:
        return {"ok": False, "error": str(e)[:120]}
    if r.status_code != 200:
        return {"ok": False, "error": _http_error(r.status_code)}
    info = r.json()
    size_kb = info.get("size", 0) or 0
    if size_kb > MAX_KB:
        return {"ok": False, "error": "Repo too large (" + str(size_kb) + " KB, limit " + str(MAX_KB) + ")"}
    dest = os.path.join(BASE, repo.replace("/", "_"))
    preview = {"repo": repo, "private": info.get("private"), "size_kb": size_kb, "saves_to": dest}
    if not confirm:
        return {"ok": True, "downloaded": False, "preview": preview,
                "message": "Preview only. Call again with confirm=True to download (code is only read, never run)."}
    try:
        z = requests.get(API + "/repos/" + repo + "/zipball", headers=_headers(tok),
                         timeout=60, stream=True)
        if z.status_code != 200:
            return {"ok": False, "error": _http_error(z.status_code)}
        data = b""
        for chunk in z.iter_content(65536):
            data += chunk
            if len(data) > MAX_ZIP:
                return {"ok": False, "error": "Zip larger than 50 MB, stopped"}
    except requests.RequestException as e:
        return {"ok": False, "error": str(e)[:120]}
    os.makedirs(BASE, exist_ok=True)
    if os.path.isdir(dest) and os.path.realpath(dest).startswith(os.path.realpath(BASE) + os.sep):
        shutil.rmtree(dest)
    try:
        res = _safe_extract(data, dest)
    except (ValueError, zipfile.BadZipFile) as e:
        return {"ok": False, "error": str(e)[:120]}
    return {"ok": True, "downloaded": True, "repo": repo, "private": info.get("private"),
            "saved_to": dest, "files": res["files"], "skipped": res["skipped"],
            "note": "Read-only copy. Use github_scan_repo to analyze. Code is never run."}
