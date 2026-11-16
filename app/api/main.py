import hmac
import os

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy import func, text

from app import config
from app.api import auth
from app.database import engine, init_db, session_scope
from app.models import Application, HumanTask, Job, Notification

local = not os.getenv("RENDER")
app = FastAPI(
    title="JobPilot AI API",
    docs_url="/api/docs" if local else None,
    redoc_url=None,
    openapi_url="/api/openapi.json" if local else None,
)
init_db()

from app.api.chat import router as chat_router, init_chat_tables  # noqa: E402

init_chat_tables()
app.include_router(chat_router)

from app.api.career import router as career_router  # noqa: E402

app.include_router(career_router)

from app.api.approvals import router as approvals_router, init_approval_tables  # noqa: E402

init_approval_tables()
app.include_router(approvals_router)

from app.api.ops import router as ops_router  # noqa: E402

app.include_router(ops_router)

from app.api.account import router as account_router  # noqa: E402

app.include_router(account_router)


class LoginBody(BaseModel):
    password: str


def iso(v):
    return v.isoformat() if v else None


@app.get("/api/ping")
def ping():
    return {"status": "ok"}


@app.post("/api/auth/login")
def login(body: LoginBody, request: Request, response: Response):
    pw = os.getenv("APP_PASSWORD", "")
    if not pw:
        raise HTTPException(503, "APP_PASSWORD is not set")
    auth.check_rate_limit(request)
    if not hmac.compare_digest(body.password.encode(), pw.encode()):
        auth.record_fail(request)
        raise HTTPException(401, "Wrong password")
    auth.clear_fails(request)
    secure = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    response.set_cookie(auth.COOKIE, auth.make_token(), httponly=True, samesite="strict",
                        secure=secure, max_age=auth.TTL, path="/")
    return {"ok": True}


@app.post("/api/auth/logout")
def logout(response: Response):
    response.delete_cookie(auth.COOKIE, path="/")
    return {"ok": True}


@app.get("/api/auth/me")
def me(user=Depends(auth.require_user)):
    return {"user": user, "login_required": bool(os.getenv("APP_PASSWORD"))}


@app.get("/api/health")
def health(user=Depends(auth.require_user)):
    def configured(ok):
        return "configured (not tested)" if ok else "missing"

    db = "error"
    try:
        with engine.connect() as c:
            c.execute(text("SELECT 1"))
        db = "ok"
    except Exception as e:
        db = "error: " + str(e)[:80]
    try:
        from app.services import secrets_store as S
        gem = S.status("GEMINI_API_KEY")["source"] != "MISSING"
    except Exception:
        gem = bool(os.getenv("GEMINI_API_KEY"))
    return {
        "database": db,
        "gemini": configured(gem),
        "smtp": configured(os.getenv("SMTP_USER") and os.getenv("SMTP_PASSWORD")),
        "imap": configured(os.getenv("IMAP_USER") and os.getenv("IMAP_PASSWORD")),
        "github": configured(os.getenv("GITHUB_TOKEN")),
        "scheduler": "not checked yet",
        "worker": "not checked yet",
        "flags": {
            "AUTO_APPLY_ENABLED": config.AUTO_APPLY_ENABLED,
            "EMAIL_APPLY_ENABLED": config.EMAIL_APPLY_ENABLED,
            "AUTOPILOT_ENABLED": config.AUTOPILOT_ENABLED,
        },
    }


@app.get("/api/dashboard")
def dashboard(user=Depends(auth.require_user)):
    from app.services.expiry import load_expired

    expired = load_expired()
    with session_scope() as s:
        jobs_total = s.query(func.count(Job.id)).scalar() or 0
        avg = s.query(func.avg(Job.match_score)).filter(Job.match_score.isnot(None)).scalar()
        by_status = {st or "Unknown": n for st, n in
                     s.query(Application.status, func.count(Application.id)).group_by(Application.status).all()}
        recent = (s.query(Application, Job).join(Job, Job.id == Application.job_id)
                  .order_by(Application.id.desc()).limit(5).all())
        top = (s.query(Job).filter(Job.match_score.isnot(None))
               .order_by(Job.match_score.desc()).limit(15).all())
        top = [j for j in top if j.id not in expired][:5]
        return {
            "jobs_total": jobs_total,
            "applications_total": sum(by_status.values()),
            "interviews": by_status.get("Interview", 0),
            "avg_match_score": round(float(avg), 1) if avg is not None else None,
            "status_counts": by_status,
            "recent_applications": [
                {"id": a.id, "job_id": j.id, "title": j.title, "company": j.company,
                 "status": a.status, "updated_at": iso(a.updated_at)} for a, j in recent],
            "top_jobs": [{"id": j.id, "title": j.title, "company": j.company,
                          "score": j.match_score, "location": j.location} for j in top],
            "pending_tasks": s.query(func.count(HumanTask.id)).filter(HumanTask.status == "Pending").scalar() or 0,
            "unread_notifications": s.query(func.count(Notification.id)).filter(Notification.is_read.in_([0, False])).scalar() or 0,
        }


@app.get("/api/jobs")
def jobs(remote: bool = False, onsite: bool = False, internship: bool = False,
         international: bool = False, q: str = "", min_score: int = -1,
         limit: int = 50, user=Depends(auth.require_user)):
    from app.services import job_filters

    rows = job_filters.search(
        remote=True if remote else None, onsite=True if onsite else None,
        internship=True if internship else None, international=True if international else None,
        keyword=q, min_score=None if min_score < 0 else min_score, limit=min(limit, 200),
        include_expired=True)
    return {"count": len(rows), "jobs": rows}


@app.get("/api/applications")
def applications(status: str = "", user=Depends(auth.require_user)):
    with session_scope() as s:
        qry = s.query(Application, Job).join(Job, Job.id == Application.job_id)
        if status:
            qry = qry.filter(Application.status == status)
        rows = qry.order_by(Application.id.desc()).limit(200).all()
        return {"count": len(rows), "applications": [
            {"id": a.id, "job_id": j.id, "title": j.title, "company": j.company,
             "status": a.status, "applied_at": iso(a.applied_at), "updated_at": iso(a.updated_at),
             "notes": a.notes or ""} for a, j in rows]}


@app.get("/api/notifications")
def notifications(limit: int = 30, user=Depends(auth.require_user)):
    with session_scope() as s:
        rows = s.query(Notification).order_by(Notification.id.desc()).limit(min(limit, 100)).all()
        return {"unread": sum(1 for n in rows if not n.is_read), "items": [
            {"id": n.id, "kind": n.kind, "title": n.title, "message": n.message,
             "is_read": bool(n.is_read), "created_at": iso(n.created_at)} for n in rows]}


@app.post("/api/notifications/read-all")
def read_all(user=Depends(auth.require_user)):
    from app.services import notifications as N

    N.mark_all_read()
    return {"ok": True}


@app.get("/api/jobs/{job_id}")
def job_detail(job_id: int, user=Depends(auth.require_user)):
    from app.services.expiry import load_expired

    with session_scope() as s:
        j = s.query(Job).filter(Job.id == job_id).first()
        if j is None:
            raise HTTPException(404, "Job not found")
        apps = s.query(Application).filter(Application.job_id == job_id).order_by(Application.id.desc()).all()
        return {
            "id": j.id, "title": j.title, "company": j.company, "location": j.location,
            "site": j.site, "url": j.job_url, "score": j.match_score,
            "description": (j.description or "")[:6000],
            "match_details": j.match_details if isinstance(j.match_details, (dict, list)) else {},
            "expired": j.id in load_expired(),
            "applications": [{"id": a.id, "status": a.status, "updated_at": iso(a.updated_at)} for a in apps],
        }


@app.post("/api/notifications/{notification_id}/read")
def read_one(notification_id: int, user=Depends(auth.require_user)):
    from app.services import notifications as N

    N.mark_read(notification_id)
    return {"ok": True}


# --- serve the Next.js static export (web/out) from the same server ---
from pathlib import Path as _P
from fastapi.staticfiles import StaticFiles as _SF

_WEB_OUT = _P(__file__).resolve().parents[2] / "web" / "out"
if _WEB_OUT.exists():
    app.mount("/", _SF(directory=str(_WEB_OUT), html=True), name="web")
