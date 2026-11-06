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


def alert_reader_job():
    """Roz platforms ki alert emails se nayi relevant jobs (sirf agar IMAP set ho)."""
    if not os.getenv("IMAP_USER"):
        return
    try:
        from app.services import alert_reader

        res = alert_reader.run_alert_reader(since_days=3, dry_run=False)
        print(f"[scheduler] alerts: new={res['new']} saved={res['saved']} notified={res['notified']}")
    except Exception as e:
        print(f"[scheduler] alert reader fail: {e}")


def expiry_scan_job():
    """Roz saved jobs ke links check karta hai aur expired jobs mark karta hai."""
    try:
        from app.services import expiry

        results = expiry.scan_jobs(limit=30, mark=True)
        dead = [r for r in results if r["state"] == "expired"]
        print(f"[scheduler] expiry: checked={len(results)} expired={len(dead)}")
        if dead:
            lines = [f"- {r['title']} @ {r['company']}" for r in dead[:10]]
            notifications.notify(
                "expired_jobs",
                f"{len(dead)} jobs expire ho gayi",
                "\n".join(lines),
                send_email=False,
            )
    except Exception as e:
        print(f"[scheduler] expiry scan fail: {e}")


def followup_reminder_job():
    """Har Monday: jin applications par 7+ din se jawab nahi aaya unki yaad dilata hai."""
    try:
        from app.services import followup

        stale = followup.find_stale(7)
        print(f"[scheduler] stale applications: {len(stale)}")
        if stale:
            lines = [f"- job {r['job_id']}: {r['title']} @ {r['company']} ({r['days']} din)" for r in stale[:10]]
            notifications.notify(
                "followup",
                f"{len(stale)} applications par follow-up banta hai",
                "\n".join(lines) + "\nChatbot me likho: generate follow-up email for job <id>",
                send_email=True,
            )
    except Exception as e:
        print(f"[scheduler] followup reminder fail: {e}")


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
    scheduler.add_job(
        alert_reader_job, "cron",
        hour=int(os.getenv("ALERT_HOUR", "7")), minute=30, id="alert_reader",
    )
    scheduler.add_job(
        expiry_scan_job, "cron",
        hour=int(os.getenv("EXPIRY_HOUR", "6")), minute=30, id="expiry_scan",
    )
    scheduler.add_job(
        followup_reminder_job, "cron",
        day_of_week="mon", hour=int(os.getenv("FOLLOWUP_HOUR", "10")), minute=0, id="followup_reminder",
    )
    return scheduler


if __name__ == "__main__":
    s = build_scheduler(blocking=True)
    print("Scheduler chal raha hai. Band karne ke liye Ctrl+C.")
    try:
        s.start()
    except (KeyboardInterrupt, SystemExit):
        print("Scheduler band.")