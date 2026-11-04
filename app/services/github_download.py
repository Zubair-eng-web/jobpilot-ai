import re
import shutil
import stat
import zipfile
from pathlib import Path

import requests

from app import config
from app.services.github_client import _headers, api_get

REPOS_DIR = config.DATA_DIR / "repos"
NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
MAX_REPO_KB = 100 * 1024        # 100 MB
MAX_UNZIPPED = 300 * 1024 * 1024
MAX_FILES = 20000


def _folder_name(full_name):
    return full_name.replace("/", "__")


def download_repo(full_name, force=False):
    """Public repo ko ZIP se download karke extract karta hai. Code run nahi karta."""
    full_name = full_name.strip().strip("/")
    if not NAME_RE.match(full_name):
        raise ValueError("Naam 'owner/repo' shakal mein do, jaise octocat/Hello-World")

    info = api_get(f"/repos/{full_name}")
    if info.get("private"):
        raise ValueError("Ye private repo hai. Abhi sirf public repos download hoti hain.")
    if info["size"] > MAX_REPO_KB:
        raise ValueError(f"Repo bari hai ({info['size'] // 1024} MB). Limit 100 MB hai.")

    dest = REPOS_DIR / _folder_name(full_name)
    if dest.exists():
        if not force:
            return {"path": str(dest), "status": "pehle se download hai"}
        shutil.rmtree(dest)
    REPOS_DIR.mkdir(parents=True, exist_ok=True)

    zip_path = REPOS_DIR / f"{_folder_name(full_name)}.zip"
    with requests.get(
        f"https://api.github.com/repos/{full_name}/zipball",
        headers=_headers(), stream=True, timeout=60,
    ) as r:
        r.raise_for_status()
        size = 0
        with open(zip_path, "wb") as f:
            for chunk in r.iter_content(1024 * 256):
                size += len(chunk)
                if size > MAX_REPO_KB * 1024:
                    f.close()
                    zip_path.unlink(missing_ok=True)
                    raise ValueError("Download limit se bada ho gaya, rok diya.")
                f.write(chunk)

    files, skipped, total = 0, 0, 0
    dest.mkdir(parents=True)
    root = dest.resolve()
    try:
        with zipfile.ZipFile(zip_path) as z:
            members = z.infolist()
            if len(members) > MAX_FILES:
                raise ValueError(f"Bohot zyada files ({len(members)}). Limit {MAX_FILES}.")
            for m in members:
                parts = m.filename.split("/", 1)       # upar ka folder hata do
                rel = parts[1] if len(parts) > 1 else ""
                if not rel or m.is_dir():
                    continue
                if stat.S_ISLNK(m.external_attr >> 16):  # symlink skip
                    skipped += 1
                    continue
                target = (dest / rel).resolve()
                if root not in target.parents:           # zip-slip rok
                    skipped += 1
                    continue
                total += m.file_size
                if total > MAX_UNZIPPED:
                    raise ValueError("Extract hone ke baad size bohot bada hai.")
                try:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with z.open(m) as src, open(target, "wb") as out:
                        shutil.copyfileobj(src, out)
                    files += 1
                except OSError:
                    skipped += 1
    except Exception:
        shutil.rmtree(dest, ignore_errors=True)
        raise
    finally:
        zip_path.unlink(missing_ok=True)

    return {
        "path": str(dest), "files": files, "skipped": skipped,
        "size_mb": round(total / 1024 / 1024, 2), "status": "download ho gayi",
    }


def list_downloaded():
    if not REPOS_DIR.exists():
        return []
    return sorted(p.name.replace("__", "/", 1) for p in REPOS_DIR.iterdir() if p.is_dir())
