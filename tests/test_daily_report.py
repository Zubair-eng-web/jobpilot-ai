from app.database import init_db
from app.services.daily_report import generate_daily_report

init_db()

print(generate_daily_report(hours=72, send_email=False))
