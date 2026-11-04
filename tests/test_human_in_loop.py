import threading
import time

from app.database import init_db
from app.services.human_in_loop import (
    create_task,
    get_pending_tasks,
    resolve_task,
    wait_for_task,
)

init_db()

task_id = create_task("otp", "Indeed ne email par OTP bheja hai, wo likho.")
print("Pending tasks:", [t["message"] for t in get_pending_tasks()])

# User ka jawab 3 second baad simulate karte hain
def user_answers():
    time.sleep(3)
    resolve_task(task_id, response="123456")

threading.Thread(target=user_answers).start()

print("Waiting for user...")
result = wait_for_task(task_id, timeout=20, poll=1)
print("Result:", result)
