from app.database import init_db
from app.services.notifications import get_unread, mark_all_read, mark_read, notify

init_db()

first = notify("new_jobs", "3 nayi jobs mili", "Python Developer ke liye 3 nayi jobs")
notify("interview", "Interview invite", "ABC Ltd ne interview ke liye bulaya", send_email=True)

print("Unread:", [(n["kind"], n["title"]) for n in get_unread()])

mark_read(first)
print("After mark_read:", len(get_unread()))

mark_all_read()
print("After mark_all_read:", len(get_unread()))
