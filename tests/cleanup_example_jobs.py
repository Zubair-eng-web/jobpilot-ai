from app.database import session_scope
from app.models import Job, Application, HumanTask

with session_scope() as s:
    jobs = s.query(Job).filter(Job.job_url.like("https://example.com/%")).all()
    ids = [j.id for j in jobs]
    if not ids:
        print("Koi example.com test job nahi mili.")
    else:
        apps = s.query(Application).filter(Application.job_id.in_(ids)).all()
        app_ids = [a.id for a in apps]
        n_tasks = 0
        if app_ids:
            n_tasks = s.query(HumanTask).filter(HumanTask.application_id.in_(app_ids)).delete(synchronize_session=False)
            s.query(Application).filter(Application.id.in_(app_ids)).delete(synchronize_session=False)
        s.query(Job).filter(Job.id.in_(ids)).delete(synchronize_session=False)
        print("Deleted jobs:", len(ids), "| applications:", len(app_ids), "| tasks:", n_tasks)
