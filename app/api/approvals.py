import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

from app import config
from app.api import auth
from app.api.career import jsonable
from app.database import engine

router = APIRouter(prefix="/api", dependencies=[Depends(auth.require_user)])
TTL_MINUTES = 10
FMT = "%Y-%m-%dT%H:%M:%S.%fZ"
ACTIONS = ("email_apply", "career_apply", "followup_send")


def init_approval_tables():
    with engine.begin() as c:
        c.execute(text(
            "CREATE TABLE IF NOT EXISTS approvals ("
            "id VARCHAR(64) PRIMARY KEY, action VARCHAR(30), job_id INTEGER, "
            "title VARCHAR(300), company VARCHAR(200), payload TEXT, preview TEXT, "
            "status VARCHAR(20), created_at VARCHAR(40), expires_at VARCHAR(40), "
            "decided_at VARCHAR(40), result TEXT)"))
        c.execute(text(
            "CREATE TABLE IF NOT EXISTS audit_log ("
            "id VARCHAR(36) PRIMARY KEY, ts VARCHAR(40), event VARCHAR(40), "
            "approval_id VARCHAR(64), detail TEXT)"))


def _stamp(dt=None):
    return (dt or datetime.now(timezone.utc)).strftime(FMT)


def _rows(sql, **params):
    with engine.connect() as c:
        return [dict(r) for r in c.execute(text(sql), params).mappings().all()]


def _exec(sql, **params):
    with engine.begin() as c:
        return c.execute(text(sql), params).rowcount


def _audit(event, approval_id=None, detail=""):
    _exec("INSERT INTO audit_log (id, ts, event, approval_id, detail) VALUES (:i, :t, :e, :a, :d)",
          i=str(uuid.uuid4()), t=_stamp(), e=event, a=approval_id, d=str(detail)[:500])


def _loads(v):
    try:
        return json.loads(v) if v else None
    except Exception:
        return None


def _item(r):
    status = r["status"]
    if status == "pending" and r["expires_at"] <= _stamp():
        status = "expired"
    return {"id": r["id"], "action": r["action"], "job_id": r["job_id"],
            "title": r["title"], "company": r["company"],
            "payload": _loads(r["payload"]), "preview": _loads(r["preview"]),
            "status": status, "created_at": r["created_at"], "expires_at": r["expires_at"],
            "decided_at": r["decided_at"], "result": _loads(r["result"])}


class NewApproval(BaseModel):
    action: str
    job_id: int = 0
    to_email: str | None = Field(default=None, max_length=200)
    application_id: int | None = None
    subject: str | None = Field(default=None, max_length=200)
    body: str | None = Field(default=None, max_length=3000)


@router.get("/approvals/flags")
def flags():
    return {"email_apply_enabled": bool(config.EMAIL_APPLY_ENABLED),
            "auto_apply_enabled": bool(config.AUTO_APPLY_ENABLED),
            "ttl_minutes": TTL_MINUTES}


@router.get("/approvals")
def list_approvals(limit: int = 50):
    rows = _rows("SELECT * FROM approvals ORDER BY created_at DESC LIMIT :l", l=max(1, min(limit, 100)))
    return {"items": [_item(r) for r in rows]}


@router.get("/audit")
def audit_log(limit: int = 50):
    return {"items": _rows(
        "SELECT ts, event, approval_id, detail FROM audit_log ORDER BY ts DESC LIMIT :l",
        l=max(1, min(limit, 200)))}


def _create_followup(body):
    from app.database import session_scope
    from app.models import Application, Job
    from app.services import followup

    if not (body.application_id and body.to_email and body.subject and body.body):
        raise HTTPException(400, "application_id, to_email, subject and body are required")
    try:
        prev = followup.send_followup(body.application_id, body.subject, body.body, body.to_email, dry_run=True)
    except ValueError as e:
        raise HTTPException(404, str(e))
    if prev.get("error"):
        raise HTTPException(400, str(prev["error"]))
    if not prev.get("matches_apply_address"):
        raise HTTPException(400, "Follow-ups can only be sent to the address used when you applied. "
                                 "Copy the draft and send it yourself, then press I sent it myself.")
    with session_scope() as s:
        a = s.query(Application).filter(Application.id == body.application_id).first()
        j = s.query(Job).filter(Job.id == a.job_id).first()
        job_id, title, company = j.id, j.title, j.company
    dup = _rows("SELECT id FROM approvals WHERE job_id=:j AND action='followup_send' AND status='pending' "
                "AND expires_at > :n", j=job_id, n=_stamp())
    if dup:
        raise HTTPException(409, "A follow-up approval for this job is already waiting")
    payload = {"application_id": body.application_id, "to_email": prev["to"],
               "subject": body.subject, "body": body.body}
    preview = dict(prev)
    preview["body"] = body.body
    aid = secrets.token_urlsafe(24)
    now = datetime.now(timezone.utc)
    _exec("INSERT INTO approvals (id, action, job_id, title, company, payload, preview, status, "
          "created_at, expires_at) VALUES (:i, :a, :j, :t, :c, :p, :v, 'pending', :n, :e)",
          i=aid, a="followup_send", j=job_id, t=title[:300], c=(company or "")[:200],
          p=json.dumps(payload), v=json.dumps(jsonable(preview)),
          n=_stamp(now), e=_stamp(now + timedelta(minutes=TTL_MINUTES)))
    _audit("created", aid, "followup_send application " + str(body.application_id))
    return _item(_rows("SELECT * FROM approvals WHERE id=:i", i=aid)[0])


@router.post("/approvals")
def create_approval(body: NewApproval):
    if body.action not in ACTIONS:
        raise HTTPException(400, "Unknown action")
    if body.action == "followup_send":
        return _create_followup(body)
    from app.services.auto_apply import get_job_by_id, is_restricted

    job = get_job_by_id(body.job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    dup = _rows("SELECT id FROM approvals WHERE job_id=:j AND action=:a AND status='pending' "
                "AND expires_at > :n", j=body.job_id, a=body.action, n=_stamp())
    if dup:
        raise HTTPException(409, "An approval for this job is already waiting")

    if body.action == "email_apply":
        from app.services.email_apply import apply_by_email

        prev = apply_by_email(body.job_id, to_email=(body.to_email or None), dry_run=True)
        if prev.get("error"):
            raise HTTPException(400, str(prev["error"]))
        payload = {"to_email": prev["to"]}
        preview = prev
    else:
        from app.services.duplicate_detector import is_duplicate

        if is_restricted(job["job_url"]):
            raise HTTPException(400, "This site is discovery only. Apply yourself on the website.")
        if is_duplicate(job["title"], job["company"], job["job_url"]):
            raise HTTPException(400, "An application for this job already exists")
        payload = {}
        preview = {"job": job["title"] + " @ " + job["company"], "url": job["job_url"],
                   "note": "The worker opens a browser on your PC. You review the form before Submit."}

    aid = secrets.token_urlsafe(24)
    now = datetime.now(timezone.utc)
    _exec("INSERT INTO approvals (id, action, job_id, title, company, payload, preview, status, "
          "created_at, expires_at) VALUES (:i, :a, :j, :t, :c, :p, :v, 'pending', :n, :e)",
          i=aid, a=body.action, j=body.job_id, t=job["title"][:300], c=(job["company"] or "")[:200],
          p=json.dumps(payload), v=json.dumps(jsonable(preview)),
          n=_stamp(now), e=_stamp(now + timedelta(minutes=TTL_MINUTES)))
    _audit("created", aid, body.action + " job " + str(body.job_id))
    return _item(_rows("SELECT * FROM approvals WHERE id=:i", i=aid)[0])


@router.post("/approvals/{aid}/approve")
def approve(aid: str):
    rows = _rows("SELECT * FROM approvals WHERE id=:i", i=aid)
    if not rows:
        raise HTTPException(404, "Approval not found")
    row = rows[0]
    if row["status"] == "pending" and row["expires_at"] <= _stamp():
        _exec("UPDATE approvals SET status='expired' WHERE id=:i AND status='pending'", i=aid)
        _audit("expired", aid)
        raise HTTPException(410, "This approval expired. Prepare a new one.")
    if row["status"] != "pending":
        raise HTTPException(409, "This approval was already used or closed")

    if row["action"] == "email_apply":
        flag_name, flag_on = "EMAIL_APPLY_ENABLED", config.EMAIL_APPLY_ENABLED
    elif row["action"] == "followup_send":
        import os

        flag_name, flag_on = "FOLLOWUP_SEND_ENABLED", os.getenv("FOLLOWUP_SEND_ENABLED", "false").strip().lower() == "true"
    else:
        flag_name, flag_on = "AUTO_APPLY_ENABLED", config.AUTO_APPLY_ENABLED
    if not flag_on:
        _audit("blocked_flag_off", aid, flag_name)
        raise HTTPException(403, flag_name + " is false in .env. Enable it deliberately, restart the API, then approve again.")

    n = _exec("UPDATE approvals SET status='executing', decided_at=:n WHERE id=:i "
              "AND status='pending' AND expires_at > :n", n=_stamp(), i=aid)
    if n != 1:
        raise HTTPException(409, "This approval was already used")
    _audit("approved", aid, row["action"] + " job " + str(row["job_id"]))

    payload = _loads(row["payload"]) or {}
    try:
        if row["action"] == "email_apply":
            from app.services.email_apply import apply_by_email

            res = apply_by_email(row["job_id"], to_email=payload.get("to_email"), dry_run=False)
        elif row["action"] == "followup_send":
            from app.services.followup import send_followup

            res = send_followup(payload["application_id"], payload["subject"], payload["body"], payload["to_email"], dry_run=False)
        else:
            from app.services.career_apply import queue_job

            res = queue_job(row["job_id"])
        failed = isinstance(res, dict) and bool(res.get("error"))
    except Exception as e:
        res, failed = {"error": str(e)[:300]}, True
    status = "failed" if failed else "executed"
    _exec("UPDATE approvals SET status=:s, result=:r WHERE id=:i",
          s=status, r=json.dumps(jsonable(res)), i=aid)
    _audit(status, aid, str(res)[:300])
    return {"status": status, "result": jsonable(res)}


@router.post("/approvals/{aid}/reject")
def reject(aid: str):
    n = _exec("UPDATE approvals SET status='rejected', decided_at=:n WHERE id=:i AND status='pending'",
              n=_stamp(), i=aid)
    if n != 1:
        if not _rows("SELECT id FROM approvals WHERE id=:i", i=aid):
            raise HTTPException(404, "Approval not found")
        raise HTTPException(409, "This approval is already closed")
    _audit("rejected", aid)
    return {"ok": True}
