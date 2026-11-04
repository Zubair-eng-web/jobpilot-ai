from app.database import session_scope
from app.models import Application, HumanTask, Job

with session_scope() as db:
    bad = db.query(Job).filter(
        Job.title.like("%Worker Test Form%") | Job.title.like("%Upload or create a resume%")
    ).all()
    ids = [j.id for j in bad]
    app_ids = [a.id for a in db.query(Application).filter(Application.job_id.in_(ids)).all()]
    db.query(HumanTask).filter(HumanTask.application_id.in_(app_ids)).delete(synchronize_session=False)
    db.query(Application).filter(Application.job_id.in_(ids)).delete(synchronize_session=False)
    db.query(Job).filter(Job.id.in_(ids)).delete(synchronize_session=False)
print("Hata diye. Job ids:", ids)
