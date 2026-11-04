from app.database import session_scope
from app.models import Application, HumanTask, Job

with session_scope() as db:
    bad = db.query(Job).filter(Job.job_url.like("%<%")).all()
    ids = [job.id for job in bad]
    app_ids = [
        application.id
        for application in db.query(Application).filter(Application.job_id.in_(ids)).all()
    ] if ids else []

    if ids:
        if app_ids:
            db.query(HumanTask).filter(
                HumanTask.application_id.in_(app_ids)
            ).delete(synchronize_session=False)
        db.query(Application).filter(Application.job_id.in_(ids)).delete(
            synchronize_session=False
        )
        db.query(Job).filter(Job.id.in_(ids)).delete(synchronize_session=False)

print("Saaf. Jobs hataein:", ids)
