import os
import re
from pathlib import Path

from app import config

ROOT = config.BASE_DIR
EXCLUDE_DIRS = {".git", "venv", ".venv", "__pycache__", "node_modules", "data",
                ".streamlit", ".idea", ".vscode", ".pytest_cache"}
EXCLUDE_FILES = {"tests/set_profile.py"}
EXCLUDE_EXT = {".db", ".sqlite", ".pyc", ".log", ".pem", ".key"}
MAX_FILE = 5 * 1024 * 1024

PATTERNS = [
    ("Google API key", re.compile("AI" + r"za[0-9A-Za-z_\-]{35}")),
    ("GitHub token", re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}")),
    ("GitHub fine-grained token", re.compile(r"github_pat_[A-Za-z0-9_]{50,}")),
    ("API key (sk- style)", re.compile(r"sk-[A-Za-z0-9_\-]{30,}")),
    ("AWS access key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("Neon password", re.compile(r"npg_[A-Za-z0-9]{10,}")),
    ("Private key block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("URL with password", re.compile(r"[a-z+]+://[^\s:/@]+:[^\s@/]{4,}@[^\s/]+")),
]
SECRET_KEY_HINT = re.compile(r"KEY|PASSWORD|TOKEN|SECRET|URL", re.I)


def env_secret_values():
    """.env ki wo values jo secret lagti hain (sirf match karne ke liye, print nahi hongi)."""
    out = {}
    path = ROOT / ".env"
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if "=" not in line or line.strip().startswith("#"):
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip("'\"")
        if SECRET_KEY_HINT.search(k) and len(v) >= 8:
            out[k] = v
    return out


def is_text(path):
    try:
        chunk = path.read_bytes()[:2000]
        chunk.decode("utf-8")
        return b"\x00" not in chunk
    except Exception:
        return False


def collect_files():
    include, excluded = [], {"dirs": 0, "files": 0}
    for dirpath, dirnames, filenames in os.walk(ROOT):
        kept = [d for d in dirnames if d not in EXCLUDE_DIRS]
        excluded["dirs"] += len(dirnames) - len(kept)
        dirnames[:] = kept
        for fn in filenames:
            p = Path(dirpath) / fn
            rel = p.relative_to(ROOT).as_posix()
            if (fn.lower().startswith(".env") or rel in EXCLUDE_FILES
                    or p.suffix.lower() in EXCLUDE_EXT):
                excluded["files"] += 1
                continue
            try:
                size = p.stat().st_size
            except OSError:
                continue
            if size > MAX_FILE:
                excluded["files"] += 1
                continue
            include.append((rel, size))
    return sorted(include), excluded


def scan_secrets(files):
    env_vals = env_secret_values()
    hits = []
    for rel, _ in files:
        p = ROOT / rel
        if not is_text(p):
            continue
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            line = line[:2000]
            label = next((l for l, pat in PATTERNS if pat.search(line)), None)
            if not label:
                label = next((f".env value ({k})" for k, v in env_vals.items() if v in line), None)
            if label:
                hits.append({"type": label, "file": rel, "line": i})
    return hits


def preview():
    files, excluded = collect_files()
    return {
        "files": files,
        "excluded": excluded,
        "secrets": scan_secrets(files),
        "has_gitignore": (ROOT / ".gitignore").exists(),
        "has_readme": (ROOT / "README.md").exists(),
    }


import base64
import time

import requests

GH = "https://api.github.com"
MAX_PUSH_FILES = 300


def _wh():
    token = os.getenv("GITHUB_WRITE_TOKEN", "").strip()
    if not token:
        raise ValueError(".env mein GITHUB_WRITE_TOKEN set karo")
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "JobPilot-FYP",
    }


def _call(method, path, **kw):
    for attempt in range(4):
        r = requests.request(method, f"{GH}{path}", headers=_wh(), timeout=60, **kw)
        if r.status_code in (403, 429) and ("rate limit" in r.text.lower() or r.headers.get("Retry-After")):
            time.sleep(int(r.headers.get("Retry-After", 20)) + attempt * 5)
            continue
        return r
    return r


def push_project(repo=None, confirm=False, message="JobPilot AI: initial commit"):
    """Preview + secrets check, phir (confirm=True par) ek commit mein push. Force push nahi."""
    repo = (repo or os.getenv("GITHUB_REPO", "")).strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        return {"error": "GITHUB_REPO 'owner/repo' shakal mein set karo (jaise Zubair-eng-web/jobpilot-ai)."}

    p = preview()
    if p["secrets"]:
        return {"error": f"{len(p['secrets'])} secret mile. Pehle test_github_publish chala kar theek karo.",
                "secrets": p["secrets"][:10]}
    if not p["files"]:
        return {"error": "Koi file upload ke liye nahi mili."}
    if len(p["files"]) > MAX_PUSH_FILES:
        return {"error": f"Bohot zyada files ({len(p['files'])}). Limit {MAX_PUSH_FILES}."}

    info = _call("GET", f"/repos/{repo}")
    if info.status_code != 200:
        return {"error": f"Repo nahi mili ya token ki ijazat nahi (status {info.status_code})."}
    info = info.json()
    if not info.get("private"):
        return {"error": "Ye repo PUBLIC hai. Pehle usay private karo (Settings, Danger Zone)."}
    if not info.get("permissions", {}).get("push"):
        return {"error": "Token ke paas is repo mein push ki ijazat nahi (Contents: Read and write chahiye)."}

    branch = info["default_branch"]
    plan = {"repo": repo, "branch": branch, "files": len(p["files"]),
            "size_kb": round(sum(s for _, s in p["files"]) / 1024)}
    if not confirm:
        return {"dry_run": True, **plan}

    ref = _call("GET", f"/repos/{repo}/git/ref/heads/{branch}")
    if ref.status_code != 200:
        return {"error": "Repo khali hai. Usay 'Add a README file' ke saath dobara banao."}
    head = ref.json()["object"]["sha"]

    tree = []
    for rel, _ in p["files"]:
        data = (ROOT / rel).read_bytes()
        b = _call("POST", f"/repos/{repo}/git/blobs",
                  json={"content": base64.b64encode(data).decode(), "encoding": "base64"})
        if b.status_code != 201:
            return {"error": f"{rel} upload nahi hui (status {b.status_code}). Kuch push nahi hua."}
        tree.append({"path": rel, "mode": "100644", "type": "blob", "sha": b.json()["sha"]})
        time.sleep(0.4)

    t = _call("POST", f"/repos/{repo}/git/trees", json={"tree": tree})
    if t.status_code != 201:
        return {"error": f"Tree nahi bani (status {t.status_code}). Kuch push nahi hua."}
    c = _call("POST", f"/repos/{repo}/git/commits",
              json={"message": message, "tree": t.json()["sha"], "parents": [head]})
    if c.status_code != 201:
        return {"error": f"Commit nahi bana (status {c.status_code}). Kuch push nahi hua."}
    u = _call("PATCH", f"/repos/{repo}/git/refs/heads/{branch}",
              json={"sha": c.json()["sha"], "force": False})
    if u.status_code != 200:
        return {"error": f"Branch update nahi hui (status {u.status_code})."}
    return {"pushed": True, **plan, "url": info["html_url"]}


import base64
import time

import requests

GH = "https://api.github.com"
MAX_PUSH_FILES = 300


def _wh():
    token = os.getenv("GITHUB_WRITE_TOKEN", "").strip()
    if not token:
        raise ValueError(".env mein GITHUB_WRITE_TOKEN set karo")
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "JobPilot-FYP",
    }


def _call(method, path, **kw):
    for attempt in range(4):
        r = requests.request(method, f"{GH}{path}", headers=_wh(), timeout=60, **kw)
        if r.status_code in (403, 429) and ("rate limit" in r.text.lower() or r.headers.get("Retry-After")):
            time.sleep(int(r.headers.get("Retry-After", 20)) + attempt * 5)
            continue
        return r
    return r


def push_project(repo=None, confirm=False, message="JobPilot AI: initial commit"):
    """Preview + secrets check, phir (confirm=True par) ek commit mein push. Force push nahi."""
    repo = (repo or os.getenv("GITHUB_REPO", "")).strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        return {"error": "GITHUB_REPO 'owner/repo' shakal mein set karo (jaise Zubair-eng-web/jobpilot-ai)."}

    p = preview()
    if p["secrets"]:
        return {"error": f"{len(p['secrets'])} secret mile. Pehle test_github_publish chala kar theek karo.",
                "secrets": p["secrets"][:10]}
    if not p["files"]:
        return {"error": "Koi file upload ke liye nahi mili."}
    if len(p["files"]) > MAX_PUSH_FILES:
        return {"error": f"Bohot zyada files ({len(p['files'])}). Limit {MAX_PUSH_FILES}."}

    info = _call("GET", f"/repos/{repo}")
    if info.status_code != 200:
        return {"error": f"Repo nahi mili ya token ki ijazat nahi (status {info.status_code})."}
    info = info.json()
    if not info.get("private"):
        return {"error": "Ye repo PUBLIC hai. Pehle usay private karo (Settings, Danger Zone)."}
    if not info.get("permissions", {}).get("push"):
        return {"error": "Token ke paas is repo mein push ki ijazat nahi (Contents: Read and write chahiye)."}

    branch = info["default_branch"]
    plan = {"repo": repo, "branch": branch, "files": len(p["files"]),
            "size_kb": round(sum(s for _, s in p["files"]) / 1024)}
    if not confirm:
        return {"dry_run": True, **plan}

    ref = _call("GET", f"/repos/{repo}/git/ref/heads/{branch}")
    if ref.status_code != 200:
        return {"error": "Repo khali hai. Usay 'Add a README file' ke saath dobara banao."}
    head = ref.json()["object"]["sha"]

    tree = []
    for rel, _ in p["files"]:
        data = (ROOT / rel).read_bytes()
        b = _call("POST", f"/repos/{repo}/git/blobs",
                  json={"content": base64.b64encode(data).decode(), "encoding": "base64"})
        if b.status_code != 201:
            return {"error": f"{rel} upload nahi hui (status {b.status_code}). Kuch push nahi hua."}
        tree.append({"path": rel, "mode": "100644", "type": "blob", "sha": b.json()["sha"]})
        time.sleep(0.4)

    t = _call("POST", f"/repos/{repo}/git/trees", json={"tree": tree})
    if t.status_code != 201:
        return {"error": f"Tree nahi bani (status {t.status_code}). Kuch push nahi hua."}
    c = _call("POST", f"/repos/{repo}/git/commits",
              json={"message": message, "tree": t.json()["sha"], "parents": [head]})
    if c.status_code != 201:
        return {"error": f"Commit nahi bana (status {c.status_code}). Kuch push nahi hua."}
    u = _call("PATCH", f"/repos/{repo}/git/refs/heads/{branch}",
              json={"sha": c.json()["sha"], "force": False})
    if u.status_code != 200:
        return {"error": f"Branch update nahi hui (status {u.status_code})."}
    return {"pushed": True, **plan, "url": info["html_url"]}
