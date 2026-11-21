"""Offline test for missed/failed job catch-up. No real job is run."""
import os
import sys
import time
from datetime import datetime, timedelta

from app import scheduler as sch

results = []


def check(name, cond):
    ok = bool(cond)
    results.append(ok)
    print(("[OK]   " if ok else "[FAIL] ") + name)


now = datetime.now().astimezone()
state = {
    "expiry_scan": (now, "ran"),
    "job_search": (now, "raised"),
    "alert_reader": (None, None),
    "daily_report": (now - timedelta(days=1), "ran"),
    "github_digest": (now, "ran"),
    "followup_reminder": (now, "ran"),
}
calls = []
orig = (sch._last_run, sch._track, time.sleep)
try:
    sch._last_run = lambda job_id: state.get(job_id, (None, None))
    sch._track = lambda job_id, func: (lambda: calls.append(job_id))
    time.sleep = lambda s: None

    sch._ATTEMPTS.clear()
    sch.run_missed_jobs(grace_minutes=-2000)
    check("only missed or failed jobs are run", sorted(calls) == ["alert_reader", "daily_report", "job_search"])

    sch._ATTEMPTS.clear()
    calls.clear()
    for _ in range(5):
        sch.run_missed_jobs(grace_minutes=-2000)
    check("a job is tried at most 3 times a day", calls.count("job_search") == 3)

    sch._ATTEMPTS.clear()
    calls.clear()
    sch.run_missed_jobs(grace_minutes=2000)
    check("jobs not yet due (grace window) are not run", calls == [])

    sch._ATTEMPTS.clear()
    calls.clear()
    sch._MISSED_LOCK.acquire()
    try:
        sch.run_missed_jobs(grace_minutes=-2000)
    finally:
        sch._MISSED_LOCK.release()
    check("no overlap while another catch-up is running", calls == [])

    sch._ATTEMPTS.clear()
    calls.clear()
    os.environ["CATCHUP_ENABLED"] = "false"
    try:
        sch.run_missed_jobs(grace_minutes=-2000)
    finally:
        os.environ.pop("CATCHUP_ENABLED", None)
    check("CATCHUP_ENABLED=false turns it off", calls == [])
finally:
    sch._last_run, sch._track, time.sleep = orig

orig_report = sch.daily_report.generate_daily_report


def boom(*a, **k):
    raise RuntimeError("simulated failure")


try:
    sch.daily_report.generate_daily_report = boom
    raised = False
    try:
        sch.daily_report_job()
    except RuntimeError:
        raised = True
    check("a failing job now raises (so it is marked failed and retried)", raised)
finally:
    sch.daily_report.generate_daily_report = orig_report

ids = sorted(j.id for j in sch.build_scheduler().get_jobs())
check("retry_missed job is registered", "retry_missed" in ids)
print("jobs:", ", ".join(ids))
print("\nResult:", "PASSED" if all(results) else "FAILED")
sys.exit(0 if all(results) else 1)
