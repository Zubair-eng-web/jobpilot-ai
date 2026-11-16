import asyncio
import os
import re
import time
from datetime import date, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse

from app import config
from app.api import auth
from app.database import session_scope
from app.models import Application, Job

router = APIRouter(prefix="/api", dependencies=[Depends(auth.require_user)])
DATA = (Path(config.BASE_DIR) / "data").resolve()
MAX_UPLOAD = 5 * 1024 * 1024
DOC_EXT = {".pdf", ".docx"}
SKIP_DIRS = {"repos", "uploads"}


def jsonable(v, depth=0):
    if depth > 8:
        return str(v)[:200]
    if v is None or isinstance(v, (bool, int, float)):
        return v
    if isinstance(v, str):
        return v[:8000]
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, dict):
        return {str(k): jsonable(x, depth + 1) for k, x in v.items()}
    if isinstance(v, (list, tuple, set)):
        return [jsonable(x, depth + 1) for x in v]
    if hasattr(v, "__table__"):
        out = {}
        for c in v.__table__.columns:
            try:
                out[c.name] = jsonable(getattr(v, c.name), depth + 1)
            except Exception:
                pass
        return out
    return str(v)[:2000]


def _job_exists(job_id):
    with session_scope() as s:
        if s.query(Job.id).filter(Job.id == job_id).first() is None:
            raise HTTPException(404, "Job not found")


def _app_exists(app_id):
    with session_scope() as s:
        if s.query(Application.id).filter(Application.id == app_id).first() is None:
            raise HTTPException(404, "Application not found")


@router.get("/resume")
def get_resume():
    from app.services.job_matcher import get_latest_resume

    try:
        r = get_latest_resume()
        return {"resume": jsonable(r) if r else None}
    except Exception as e:
        raise HTTPException(500, "Could not read resume: " + str(e)[:200])


@router.post("/resume/upload")
async def resume_upload(request: Request, filename: str, target_role: str = ""):
    ext = Path(filename).suffix.lower()
    if ext not in DOC_EXT:
        raise HTTPException(400, "Only PDF or DOCX files are allowed")
    try:
        if int(request.headers.get("content-length", "0")) > MAX_UPLOAD:
            raise HTTPException(413, "File is larger than 5 MB")
    except ValueError:
        pass
    body = await request.body()
    if not body:
        raise HTTPException(400, "Empty file")
    if len(body) > MAX_UPLOAD:
        raise HTTPException(413, "File is larger than 5 MB")
    if ext == ".pdf" and not body.startswith(b"%PDF"):
        raise HTTPException(400, "This does not look like a real PDF")
    if ext == ".docx" and not body.startswith(b"PK"):
        raise HTTPException(400, "This does not look like a real DOCX")
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", Path(filename).stem)[:60] or "resume"
    folder = DATA / "uploads"
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / f"{safe}_{int(time.time())}{ext}"
    dest.write_bytes(body)
    from app.services.resume_analyzer import process_resume

    try:
        result = await asyncio.to_thread(process_resume, str(dest), target_role[:100])
    except Exception as e:
        raise HTTPException(500, "Resume analysis failed: " + str(e)[:200])
    return {"ok": True, "result": jsonable(result)}


def _doc_files():
    out = []
    if not DATA.exists():
        return out
    for root, dirs, files in os.walk(DATA):
        if Path(root) == DATA:
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            p = Path(root) / f
            if p.suffix.lower() not in DOC_EXT:
                continue
            try:
                rel = p.resolve().relative_to(DATA)
                st = p.stat()
            except (ValueError, OSError):
                continue
            out.append({"path": rel.as_posix(), "name": p.name,
                        "size": st.st_size, "modified": st.st_mtime})
    out.sort(key=lambda x: x["modified"], reverse=True)
    return out[:200]


@router.get("/documents")
def list_documents():
    return {"items": _doc_files()}


@router.get("/documents/file")
def document_file(path: str):
    try:
        p = (DATA / path).resolve()
        rel = p.relative_to(DATA)
    except (ValueError, OSError):
        raise HTTPException(400, "Invalid path")
    if p.suffix.lower() not in DOC_EXT or not p.is_file() or rel.parts[0] in SKIP_DIRS:
        raise HTTPException(404, "File not found")
    return FileResponse(p, filename=p.name)


@router.post("/documents/generate/{job_id}")
def generate_docs(job_id: int):
    _job_exists(job_id)
    from app.services.document_generator import generate_documents

    try:
        return {"result": jsonable(generate_documents(job_id))}
    except Exception as e:
        raise HTTPException(500, "Document generation failed: " + str(e)[:200])


@router.post("/interviews/prep/{job_id}")
def interview_prep(job_id: int, questions: int = 10):
    _job_exists(job_id)
    from app.services.interview_prep import generate_interview_prep

    try:
        return {"result": jsonable(generate_interview_prep(job_id, max(3, min(questions, 15))))}
    except Exception as e:
        raise HTTPException(500, "Interview prep failed: " + str(e)[:200])


@router.get("/followups")
def followups(days: int = 7):
    from app.services import followup

    try:
        return {"items": jsonable(followup.due_followups(days=max(1, min(days, 60))))}
    except Exception as e:
        raise HTTPException(500, "Could not load follow-ups: " + str(e)[:200])


@router.post("/followups/{app_id}/draft")
def followup_draft(app_id: int, kind: str = "applied"):
    _app_exists(app_id)
    from app.services import followup

    kind = re.sub(r"[^a-z_]", "", kind.lower())[:20] or "applied"
    try:
        return {"result": jsonable(followup.draft_followup(app_id, kind))}
    except Exception as e:
        raise HTTPException(500, "Draft failed: " + str(e)[:200])


@router.post("/followups/{app_id}/done")
def followup_done(app_id: int):
    _app_exists(app_id)
    from app.services import followup

    return {"result": jsonable(followup.mark_followup_done(app_id))}
