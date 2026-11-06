import os
import re

from app.llm import generate_text

SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "__pycache__", "dist", "build", ".next"}
CODE_EXT = {".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go", ".php", ".rb", ".sh", ".yml", ".yaml", ".json", ".env"}
MAX_FILE_BYTES = 300_000
MAX_FILES = 400

RULES = [
    ("high", "hardcoded-secret", re.compile(r"""(?i)(api[_-]?key|secret|token|password|passwd)\s*[:=]\s*['"][A-Za-z0-9_\-/+=]{12,}['"]""")),
    ("high", "private-key", re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("high", "github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("high", "shell-true", re.compile(r"subprocess\.\w+\(.*shell\s*=\s*True")),
    ("medium", "eval-exec", re.compile(r"(?<![\w.])(eval|exec)\s*\(")),
    ("medium", "tls-verify-off", re.compile(r"verify\s*=\s*False")),
    ("medium", "pickle-load", re.compile(r"pickle\.loads?\(")),
    ("medium", "sql-fstring", re.compile(r"""(?i)execute\(\s*f['"].*(select|insert|update|delete)""")),
    ("low", "bare-except", re.compile(r"^\s*except\s*:\s*$")),
    ("low", "todo-fixme", re.compile(r"(?i)\b(TODO|FIXME|HACK)\b")),
    ("low", "debug-true", re.compile(r"(?i)debug\s*=\s*True")),
]

MASK = re.compile(r"""(['"])[A-Za-z0-9_\-/+=]{12,}\1""")


def _iter_files(root):
    n = 0
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for name in fn:
            ext = os.path.splitext(name)[1].lower()
            if ext in CODE_EXT or name == ".env":
                p = os.path.join(dp, name)
                try:
                    if os.path.getsize(p) > MAX_FILE_BYTES:
                        continue
                except OSError:
                    continue
                n += 1
                if n > MAX_FILES:
                    return
                yield p


def scan_path(root):
    findings = []
    files = 0
    for p in _iter_files(root):
        files += 1
        rel = os.path.relpath(p, root)
        if os.path.basename(p) == ".env":
            findings.append({"severity": "high", "rule": "env-file-committed", "file": rel, "line": 0, "snippet": ""})
        try:
            lines = open(p, encoding="utf-8", errors="ignore").read().splitlines()
        except Exception:
            continue
        for i, line in enumerate(lines, 1):
            for sev, rule, rx in RULES:
                if rx.search(line):
                    snippet = MASK.sub("'***'", line.strip())[:120]
                    findings.append({"severity": sev, "rule": rule, "file": rel, "line": i, "snippet": snippet})
    order = {"high": 0, "medium": 1, "low": 2}
    findings.sort(key=lambda f: (order[f["severity"]], f["file"], f["line"]))
    counts = {"high": 0, "medium": 0, "low": 0}
    for f in findings:
        counts[f["severity"]] += 1
    return {"files_scanned": files, "counts": counts, "findings": findings}


def find_repo_dir(repo, base="data/repos"):
    key = repo.replace("/", "_").replace("\\", "_").lower()
    if not os.path.isdir(base):
        return None
    for name in os.listdir(base):
        full = os.path.join(base, name)
        if os.path.isdir(full) and key in name.lower():
            return full
    return None


def scan_repo(repo, use_ai=False, max_findings=30):
    if not re.match(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$", repo or ""):
        return {"ok": False, "error": "repo must look like owner/repo"}
    path = find_repo_dir(repo)
    if not path:
        return {"ok": False, "error": "Repo not downloaded yet. Download it first (code is only read, never run)."}
    res = scan_path(path)
    out = {"ok": True, "repo": repo, "files_scanned": res["files_scanned"],
           "counts": res["counts"], "findings": res["findings"][:max_findings],
           "more": max(0, len(res["findings"]) - max_findings), "ai_review": ""}
    if use_ai and res["findings"]:
        lines = ["- [" + f["severity"] + "] " + f["rule"] + " in " + f["file"] + ":" + str(f["line"]) + "  " + f["snippet"]
                 for f in res["findings"][:15]]
        prompt = ("Below are automatic code-scan findings (secret values are masked). "
                  "In 5 short bullets say which are most likely real problems and how to fix each. "
                  "Use only the given facts; do not invent files or code.\n" + "\n".join(lines))
        try:
            out["ai_review"] = str(generate_text(prompt, temperature=0.2))
        except Exception as e:
            out["ai_review"] = "AI review skipped: " + str(e)[:80]
    return out
