from app.database import init_db
from app.services.career_apply import run_worker

if __name__ == "__main__":
    init_db()
    run_worker()
