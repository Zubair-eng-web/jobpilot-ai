from datetime import datetime, timedelta

from app import config
from app.database import session_scope
from app.llm import generate_text
from app.models import Job
from app.services import human_in_loop, notifications, tracker


def build_report_data(hours=24):
    """Pichhle `hours` ghanton ka data jama karta hai."""
    since = datetime.utcnow() - timedelta(hours=hours)

    with session_scope() as db:
        new_jobs = (
            db.query(Job)
            .filter(Job.created_at >= since, Job.match_score >= 0)
            .order_by(Job.match_score.desc())
            .all()
        )
        top_matches = [
            {
                "title": j.title,
                "company": j.company,
                "score": j.match_score,
                "url": j.job_url,
            }
            for j in new_jobs[:5]
        ]
        new_count = len(new_jobs)
        qualifying = sum(1 for j in new_jobs if j.match_score >= config.MATCH_THRESHOLD)

    return {
        "new_jobs": new_count,
        "qualifying_jobs": qualifying,
        "top_matches": top_matches,
        "status_summary": tracker.get_summary(),
        "pending_tasks": human_in_loop.get_pending_tasks(),
        "unread_notifications": notifications.get_unread(),
    }


def format_report(data):
    """Data ko seedha, saaf text report mein badalta hai."""
    lines = [
        f"JobPilot Daily Report - {datetime.now().strftime('%Y-%m-%d')}",
        "",
        f"Nayi jobs: {data['new_jobs']} (threshold {config.MATCH_THRESHOLD}% se upar: {data['qualifying_jobs']})",
        "",
        "Top matches:",
    ]
    if data["top_matches"]:
        for m in data["top_matches"]:
            lines.append(f"- {m['score']:.0f}% | {m['title']} @ {m['company']}")
    else:
        lines.append("- Koi nayi job nahi mili")

    lines += ["", "Applications:"]
    for status, count in data["status_summary"].items():
        lines.append(f"- {status}: {count}")

    lines += ["", f"Aapke action ke liye pending tasks: {len(data['pending_tasks'])}"]
    for t in data["pending_tasks"]:
        lines.append(f"- [{t['task_type']}] {t['message']}")

    lines += ["", f"Unread notifications: {len(data['unread_notifications'])}"]
    for n in data["unread_notifications"][:5]:
        lines.append(f"- {n['title']}")

    return "\n".join(lines)


def generate_summary(report_text):
    """Gemini se 2-3 line ki friendly summary (sirf report ke facts par)."""
    prompt = f"""
Write a 2-3 sentence friendly summary of this job search report for the user.
Use ONLY facts from the report. Mention what needs their attention first.
Reply in simple Roman Urdu.

{report_text}
"""
    return generate_text(prompt, temperature=0.4)


def generate_daily_report(hours=24, send_email=False, with_summary=True):
    """Agent aur scheduler isi ko call karenge. Poori report text return karta hai."""
    data = build_report_data(hours)
    report = format_report(data)

    if with_summary:
        try:
            report = f"{generate_summary(report)}\n\n{report}"
        except Exception as e:
            print(f"[daily_report] summary skip: {e}")

    if send_email:
        notifications.notify("info", "Daily Report", report, send_email=True)
    return report