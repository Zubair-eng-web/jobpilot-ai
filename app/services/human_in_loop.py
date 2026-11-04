import time
from datetime import datetime

from app.database import session_scope
from app.models import HumanTask

TASK_TYPES = ["captcha", "otp", "assessment", "question"]


def _to_dict(t):
    return {
        "task_id": t.id,
        "application_id": t.application_id,
        "task_type": t.task_type,
        "message": t.message,
        "status": t.status,
        "response": t.response,
        "created_at": t.created_at.strftime("%Y-%m-%d %H:%M"),
    }


def create_task(task_type, message, application_id=None, email=False):
    """User ke liye naya task banata hai. email=True ho to email par alert bhejta hai."""
    if task_type not in TASK_TYPES:
        raise ValueError(f"task_type in mein se ho: {TASK_TYPES}")

    with session_scope() as db:
        task = HumanTask(
            application_id=application_id,
            task_type=task_type,
            message=message,
        )
        db.add(task)
        db.flush()
        task_id = task.id

    if email:
        from app.services import notifications

        notifications.notify(
            "action_needed", f"Action chahiye: {task_type}", message, send_email=True
        )
    return task_id


def get_pending_tasks():
    """Wo saare tasks jin par user ka jawab baaki hai."""
    with session_scope() as db:
        rows = (
            db.query(HumanTask)
            .filter(HumanTask.status == "Pending")
            .order_by(HumanTask.id)
            .all()
        )
        return [_to_dict(t) for t in rows]


def resolve_task(task_id, response=""):
    """User ne kaam kar diya (ya jawab diya). Task Done ho jata hai."""
    with session_scope() as db:
        task = db.get(HumanTask, task_id)
        if not task:
            raise ValueError(f"Task {task_id} nahi mila")
        task.status = "Done"
        task.response = response
        task.resolved_at = datetime.utcnow()
        return True


def cancel_task(task_id):
    """User ne task skip/cancel kar diya."""
    with session_scope() as db:
        task = db.get(HumanTask, task_id)
        if not task:
            raise ValueError(f"Task {task_id} nahi mila")
        task.status = "Cancelled"
        task.resolved_at = datetime.utcnow()
        return True


def wait_for_task(task_id, timeout=300, poll=3):
    """
    Auto-apply yahan ruk kar user ka intezar karta hai.
    Return: {"status": "Done"/"Cancelled"/"Timeout", "response": "..."}
    """
    waited = 0
    while waited < timeout:
        with session_scope() as db:
            task = db.get(HumanTask, task_id)
            if task and task.status != "Pending":
                return {"status": task.status, "response": task.response}
        time.sleep(poll)
        waited += poll
    return {"status": "Timeout", "response": ""}