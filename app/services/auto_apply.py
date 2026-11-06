import re
from datetime import datetime

from playwright.sync_api import sync_playwright

from app import config
from app.database import session_scope
from app.models import Application, Job
from app.services import human_in_loop, tracker
from app.services.document_generator import generate_documents
from app.services.duplicate_detector import is_duplicate

RESTRICTED_SITES = ("indeed.com", "linkedin.com", "glassdoor.com", "remotive.com",
                    "rozee.pk", "mustakbil.com", "wellfound.com", "angel.co")
APPLY_TEXTS = ["Easy Apply", "Apply now", "Apply"]
SUBMIT_TEXTS = ["Submit application", "Submit", "Send application"]
SUCCESS_WORDS = [
    "application submitted",
    "thank you for applying",
    "successfully applied",
    "application received",
]
BLOCK_WORDS = {
    "captcha": ["captcha", "verify you are human", "not a robot"],
    "otp": ["verification code", "one-time", "enter the code"],
}
LOGIN_WORDS = ["sign in", "log in", "login"]


def is_restricted(job_url):
    """Indeed/LinkedIn par automated apply ToS ke against hai."""
    url = (job_url or "").lower()
    if any(site in url for site in RESTRICTED_SITES):
        return True
    try:  # alert platforms (platforms.json) sirf discovery hain, apply nahi
        from app.services.platforms import load_platforms

        return any(d in url for cfg in load_platforms().values() for d in cfg["link_domains"])
    except Exception:
        return False


def applied_today():
    """Aaj kitni applications 'Applied' hui hain (daily limit ke liye)."""
    start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    with session_scope() as db:
        return (
            db.query(Application)
            .filter(Application.status == "Applied", Application.updated_at >= start)
            .count()
        )


def get_candidates(min_score):
    """Wo jobs jin par abhi koi application nahi bani aur score kaafi hai."""
    with session_scope() as db:
        rows = (
            db.query(Job)
            .outerjoin(Application, Application.job_id == Job.id)
            .filter(Application.id.is_(None), Job.match_score >= min_score)
            .order_by(Job.match_score.desc())
            .all()
        )
        return [
            {
                "id": j.id,
                "title": j.title,
                "company": j.company,
                "job_url": j.job_url,
                "score": j.match_score,
            }
            for j in rows
        ]


def get_job_by_id(job_id):
    """Ek specific job dict ki shakal mein. Na mile to None."""
    with session_scope() as db:
        j = db.get(Job, job_id)
        if not j:
            return None
        return {
            "id": j.id,
            "title": j.title,
            "company": j.company,
            "job_url": j.job_url,
            "score": j.match_score,
        }


def _click_first(page, texts):
    """Diye gaye texts wala pehla button/link click karta hai. True agar click hua."""
    for text in texts:
        for role in ("button", "link"):
            loc = page.get_by_role(role, name=re.compile(text, re.I))
            if loc.count() > 0:
                try:
                    loc.first.click(timeout=4000)
                    page.wait_for_timeout(2000)
                    return True
                except Exception:
                    continue
    return False


def _page_text(page):
    try:
        return page.inner_text("body").lower()
    except Exception:
        return ""


def _handle_blocks(page, application_id):
    """CAPTCHA/OTP/login mile to user ko task deta hai aur intezar karta hai."""
    text = _page_text(page)

    for task_type, words in BLOCK_WORDS.items():
        if any(w in text for w in words):
            task_id = human_in_loop.create_task(
                task_type,
                f"Browser window mein {task_type.upper()} complete karo, phir task Done karo.",
                application_id,
            )
            result = human_in_loop.wait_for_task(task_id, timeout=300)
            return result["status"] == "Done"

    if any(w in page.url.lower() or w in text[:600] for w in LOGIN_WORDS):
        task_id = human_in_loop.create_task(
            "question",
            "Browser window mein khud login karo, phir task Done karo.",
            application_id,
        )
        result = human_in_loop.wait_for_task(task_id, timeout=300)
        return result["status"] == "Done"

    return True


def _submit_in_browser(job_url, resume_path, application_id):
    """Browser khol kar apply try karta hai. Return: submitted / unconfirmed / blocked."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # user dekh sake aur CAPTCHA kar sake
        page = browser.new_page()
        try:
            page.goto(job_url, timeout=45000)
            page.wait_for_timeout(3000)

            _click_first(page, APPLY_TEXTS)

            if not _handle_blocks(page, application_id):
                return "blocked"

            files = page.locator("input[type=file]")
            if files.count() > 0:
                files.first.set_input_files(resume_path)
                page.wait_for_timeout(1500)

            _click_first(page, SUBMIT_TEXTS)
            page.wait_for_timeout(4000)

            text = _page_text(page)
            if any(w in text for w in SUCCESS_WORDS):
                return "submitted"
            return "unconfirmed"
        except Exception as e:
            print(f"[auto_apply] browser error: {e}")
            return "unconfirmed"
        finally:
            browser.close()


def apply_to_job(job):
    """Ek job par poora flow: documents -> application -> browser -> status."""
    if is_restricted(job["job_url"]):
        return {
            "job": job["title"],
            "company": job["company"],
            "outcome": "restricted_site",
        }

    docs = generate_documents(job["id"])
    app_id = tracker.create_application(
        job["id"],
        resume_path=docs["resume_path"],
        cover_letter_path=docs["cover_letter_path"],
        status="Pending",
    )

    outcome = _submit_in_browser(job["job_url"], docs["resume_path"], app_id)

    if outcome == "submitted":
        tracker.update_status(app_id, "Applied", notes="Auto-applied, success message mila")
    else:
        tracker.update_status(app_id, "Pending", notes=f"Auto-apply result: {outcome}")
        human_in_loop.create_task(
            "question",
            f"{job['title']} @ {job['company']}: apply confirm nahi hua ({outcome}). "
            f"Link khud check karo: {job['job_url']}",
            app_id,
        )
    return {"job": job["title"], "company": job["company"], "outcome": outcome}


def run_auto_apply(dry_run=True, min_score=None, max_jobs=None, job_id=None):
    """
    job_id diya to sirf wahi job (threshold ignore, kyunki user ne khud chuni).
    job_id nahi diya to threshold se upar wali jobs.
    Asli apply ke liye dry_run=False aur AUTO_APPLY_ENABLED=true dono chahiye.
    """
    min_score = config.MATCH_THRESHOLD if min_score is None else min_score

    if not dry_run and not config.AUTO_APPLY_ENABLED:
        return {"error": "Auto-apply band hai. .env mein AUTO_APPLY_ENABLED=true karo."}

    remaining = config.MAX_APPLICATIONS_PER_DAY - applied_today()
    if remaining <= 0:
        return {"error": "Aaj ki daily limit poori ho gayi."}

    if job_id is not None:
        job = get_job_by_id(job_id)
        if not job:
            return {"error": f"Job id {job_id} nahi mili."}
        if is_duplicate(job["title"], job["company"], job["job_url"]):
            return {"error": "Is job par pehle se application bani hui hai."}
        if dry_run:
            return {"dry_run": True, "would_apply": [job], "skipped_duplicates": []}
        return {
            "dry_run": False,
            "results": [apply_to_job(job)],
            "skipped_duplicates": [],
        }

    if max_jobs:
        remaining = min(remaining, max_jobs)

    selected, skipped = [], []
    for job in get_candidates(min_score):
        if len(selected) >= remaining:
            break
        if is_duplicate(job["title"], job["company"], job["job_url"]):
            skipped.append(job["title"])
            continue
        selected.append(job)

    if dry_run:
        return {"dry_run": True, "would_apply": selected, "skipped_duplicates": skipped}

    results = [apply_to_job(job) for job in selected]
    return {"dry_run": False, "results": results, "skipped_duplicates": skipped}