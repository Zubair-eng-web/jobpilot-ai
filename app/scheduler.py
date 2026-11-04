import os

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.schedulers.blocking import BlockingScheduler

from app import config
from app.database import init_db
from app.services import (
    career_apply,
    daily_report,
    discovery,
    email_monitor,
    job_matcher,
    job_search,
    notifications,
)


def email_check_job():
    """Inbox check. IMAP set na ho ya error aaye to scheduler band nahi hota."""
    try:
        report = email_monitor.check_emails()
        print(f"[scheduler] emails checked, relevant: {len(report)}")
    except Exception as e:
        print(f"[scheduler] email check skip: {e}")


def daily_report_job():
    try:
        daily_report.generate_daily_report(hours=24, send_email=True)
        print("[scheduler] daily report bhej di")
    except Exception as e:
        print(f"[scheduler] daily report fail: {e}")


def job_search_job():
    """Indeed + legal sources se jobs dhoondta hai, match karta hai, notify karta hai."""
    try:
        total_new = 0
        term = os.getenv("SEARCH_TERM", "").strip()
        if term:
            found = job_search.search_and_save(
                term,
                os.getenv("SEARCH_LOCATION", ""),
                country=os.getenv("SEARCH_COUNTRY", "USA"),
            )
            total_new += found["new"]
        discovered = discovery.discover_all()
        total_new += discovered.get("new", 0)

        if total_new == 0:
            print("[scheduler] koi nayi job nahi mili")
            return

        results = job_matcher.match_jobs(delay=4.5)
        good = [r for r in results if r["qualifies"]]
        print(f"[scheduler] new: {total_new}, qualifying: {len(good)}")
        if config.AUTOPILOT_ENABLED:
            room = config.AUTOPILOT_MAX_PER_DAY
            queued = []
            for result in good:
                if len(queued) >= room:
                    break
                response = career_apply.queue_job(result["job_id"])
                if response.get("queued"):
                    queued.append(result["title"])
            if queued:
                print(f"[scheduler] autopilot queue: {queued}")
        if good:
            lines = [f"- {r['score']:.0f}% {r['title']} @ {r['company']}" for r in good[:5]]
            notifications.notify(
                "new_jobs",
                f"{len(good)} nayi matching jobs mili",
                "\n".join(lines),
                send_email=True,
            )
    except Exception as e:
        print(f"[scheduler] job search fail: {e}")


def github_digest_job():
    """Roz nayi AI repos ki email (sirf agar GITHUB_TOKEN set ho)."""
    if not os.getenv("GITHUB_TOKEN"):
        return
    try:
        from app.services import github_digest

        print("[scheduler] github:", github_digest.send_digest())
    except Exception as e:
        print(f"[scheduler] github digest fail: {e}")


def build_scheduler(blocking=False):
    init_db()
    scheduler = BlockingScheduler() if blocking else BackgroundScheduler()
    scheduler.add_job(email_check_job, "interval", minutes=30, id="email_check")
    scheduler.add_job(
        daily_report_job, "cron",
        hour=int(os.getenv("REPORT_HOUR", "8")), minute=0, id="daily_report",
    )
    scheduler.add_job(
        job_search_job, "cron",
        hour=int(os.getenv("SEARCH_HOUR", "7")), minute=0, id="job_search",
    )
    scheduler.add_job(
        github_digest_job, "cron",
        hour=int(os.getenv("GITHUB_DIGEST_HOUR", "9")), minute=0, id="github_digest",
    )
    return scheduler


if __name__ == "__main__":
    s = build_scheduler(blocking=True)
    print("Scheduler chal raha hai. Band karne ke liye Ctrl+C.")
    try:
        s.start()
    except (KeyboardInterrupt, SystemExit):
        print("Scheduler band.")