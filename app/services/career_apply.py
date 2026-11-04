import re
import time
from datetime import datetime

from playwright.sync_api import sync_playwright

from app import config
from app.database import session_scope
from app.models import Application, Job
from app.services import human_in_loop, notifications, tracker
from app.services.auto_apply import (
    APPLY_TEXTS,
    SUBMIT_TEXTS,
    SUCCESS_WORDS,
    _click_first,
    _page_text,
    applied_today,
    is_restricted,
)
from app.services.document_generator import generate_documents
from app.services.duplicate_detector import is_duplicate
from app.services.form_filler import fill_form
from app.services.job_matcher import get_latest_resume
from app.services.profile import load_profile

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"\+?\d[\d\s\-]{8,}\d")

# (pattern, profile key). Order matters: pehla match jeet-ta hai.
FIELD_MAP = [
    (r"first.?name|given.?name", "first_name"),
    (r"last.?name|surname|family.?name", "last_name"),
    (r"full.?name|your.?name|(^|\s)name(\s|$)", "name"),
    (r"e-?mail", "email"),
    (r"phone|mobile|contact.?number|whatsapp", "phone"),
]
FIELD_SELECTOR = (
    "input:not([type=hidden]):not([type=file]):not([type=checkbox])"
    ":not([type=radio]):not([type=submit]):not([type=button]), textarea"
)

CAPTCHA_PHRASES = [
    "verify you are human",
    "not a robot",
    "security check",
    "select all images",
    "complete the captcha",
    "solve the captcha",
]
OTP_PHRASES = [
    "verification code",
    "one-time password",
    "enter the code we sent",
    "enter the otp",
]
CAPTCHA_FRAMES = (
    "iframe[src*='recaptcha'], iframe[src*='hcaptcha'], "
    "iframe[src*='challenges.cloudflare.com']"
)


def get_profile():
    """Resume se naam, email, phone nikalta hai (kuch invent nahi karta)."""
    text = get_latest_resume()["raw_text"] or ""
    name = next((line.strip() for line in text.splitlines() if line.strip()), "")
    email = EMAIL_RE.search(text)
    phone = PHONE_RE.search(text)
    parts = name.split()
    return {
        "name": name,
        "first_name": parts[0] if parts else "",
        "last_name": " ".join(parts[1:]),
        "email": email.group(0) if email else "",
        "phone": phone.group(0).strip() if phone else "",
    }


def autopilot_applied_today():
    """Aaj autopilot se kitni applications submit hui hain."""
    start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    with session_scope() as db:
        return (
            db.query(Application)
            .filter(
                Application.status == "Applied",
                Application.updated_at >= start,
                Application.notes.like("%Autopilot%"),
            )
            .count()
        )


def autopilot_ok(job, result, resume_text, profile):
    """Return (True, '') ya (False, wajah). Autopilot ki saari shartein yahin hain."""
    if not config.AUTOPILOT_ENABLED:
        return False, "AUTOPILOT_ENABLED=false"
    if (job.get("score") or 0) < config.AUTOPILOT_MIN_SCORE:
        return False, f"score {job.get('score')} < {config.AUTOPILOT_MIN_SCORE}"
    if len(job.get("description") or "") < 400:
        return False, "job description chhoti hai, score par bharosa nahi"
    if result["unresolved"]:
        return False, "kuch required fields ka jawab nahi"
    if not config.AUTOPILOT_ALLOW_AI_TEXT and any(
        source == "ai" for _, source in result["filled"]
    ):
        return False, "form mein AI ka likha jawab hai, review chahiye"
    if "[TEMP" in (resume_text or ""):
        return False, "resume mein [TEMP] placeholder hai"
    if not profile.get("email") or not profile.get("phone"):
        return False, "profile mein email ya phone nahi"
    if autopilot_applied_today() >= config.AUTOPILOT_MAX_PER_DAY:
        return False, "aaj ki autopilot limit poori"
    return True, ""


def _label_of(page, el):
    """Field ka insani naam (label, placeholder ya name)."""
    try:
        el_id = el.get_attribute("id")
        if el_id:
            lab = page.locator(f"label[for='{el_id}']")
            if lab.count() > 0:
                return lab.first.inner_text().strip()
        return (
            el.get_attribute("aria-label")
            or el.get_attribute("placeholder")
            or el.get_attribute("name")
            or "unknown field"
        )
    except Exception:
        return "unknown field"


def fill_basic_fields(page, profile):
    """Sirf naam/email/phone bharta hai. Return: (filled_count, missing_required_labels)."""
    filled, missing = 0, []
    fields = page.locator(FIELD_SELECTOR)
    for i in range(fields.count()):
        el = fields.nth(i)
        try:
            if not el.is_visible() or el.input_value():
                continue
            attrs = " ".join(
                (el.get_attribute(attribute) or "")
                for attribute in ("name", "id", "placeholder", "aria-label", "type")
            ).lower()
            attrs += " " + _label_of(page, el).lower()

            value = ""
            for pattern, key in FIELD_MAP:
                if re.search(pattern, attrs):
                    value = profile.get(key, "")
                    break
            if value:
                el.fill(value)
                filled += 1
            elif el.get_attribute("required") is not None or el.get_attribute(
                "aria-required"
            ) == "true":
                missing.append(_label_of(page, el))
        except Exception:
            continue
    return filled, missing


def queue_job(job_id):
    """Job ko worker ki queue mein daalta hai (browser nahi kholta)."""
    with session_scope() as db:
        j = db.get(Job, job_id)
        if not j:
            return {"error": f"Job id {job_id} nahi mili."}
        job = {"title": j.title, "company": j.company, "job_url": j.job_url}

    if is_restricted(job["job_url"]):
        return {
            "error": "Indeed/LinkedIn par auto-apply block hai. Company career page ka link add_job se add karo."
        }
    if is_duplicate(job["title"], job["company"], job["job_url"]):
        return {"error": "Is job par pehle se application bani hui hai."}

    app_id = tracker.create_application(job_id, status="Queued")
    return {
        "queued": True,
        "application_id": app_id,
        "job": f"{job['title']} @ {job['company']}",
    }


def _next_queued():
    with session_scope() as db:
        application = (
            db.query(Application)
            .filter(Application.status == "Queued")
            .order_by(Application.id)
            .first()
        )
        return application.id if application else None


def detect_block(page):
    """Return 'captcha' / 'otp' / 'login' when a user action is required."""
    text = _page_text(page)
    if any(phrase in text for phrase in CAPTCHA_PHRASES):
        return "captcha"

    try:
        frames = page.locator(CAPTCHA_FRAMES)
        for index in range(frames.count()):
            box = frames.nth(index).bounding_box()
            if box and box["width"] >= 290 and box["height"] >= 60:
                return "captcha"
    except Exception as error:
        print(f"[worker] CAPTCHA frame detection failed: {error}")

    if any(phrase in text for phrase in OTP_PHRASES):
        return "otp"

    try:
        if page.locator("input[type=password]:visible").count() > 0:
            return "login"
    except Exception as error:
        print(f"[worker] Login field detection failed: {error}")
    return None


def handle_block(page, app_id, job, wait_s=None):
    """
    Return 'clear', 'solved', 'timeout', or 'skipped' for a detected user action.
    """
    kind = detect_block(page)
    if not kind:
        return "clear"

    wait_s = config.HUMAN_WAIT_MINUTES * 60 if wait_s is None else wait_s
    todo = {
        "captcha": "CAPTCHA hal karo",
        "otp": "OTP/verification code browser mein khud daalo",
        "login": "browser mein khud login karo",
    }[kind]
    msg = (
        f"{job['title']} @ {job['company']}: {todo}. Browser window khuli hai. "
        f"{wait_s // 60 or 1} minute ke andar karke sidebar mein Done dabao."
    )
    task_type = kind if kind in ("captcha", "otp") else "question"
    task_id = human_in_loop.create_task(task_type, msg, app_id, email=True)
    result = human_in_loop.wait_for_task(task_id, timeout=wait_s, poll=3)

    if result["status"] == "Done":
        page.wait_for_timeout(1500)
        return "solved"
    if result["status"] == "Timeout":
        human_in_loop.cancel_task(task_id)
        return "timeout"
    return "skipped"


def _stop_outcome(result):
    """Map a stopped block interaction to its application outcome."""
    return {"timeout": "waiting_user", "skipped": "cancelled"}.get(result)


def process_application(app_id):
    """Ek Queued application browser se apply karta hai. Outcome string return karta hai."""
    with session_scope() as db:
        application = db.get(Application, app_id)
        if not application:
            raise ValueError(f"Application id {app_id} nahi mili")
        j = db.get(Job, application.job_id)
        if not j:
            raise ValueError(f"Job id {application.job_id} nahi mili")
        job = {
            "id": j.id,
            "title": j.title,
            "company": j.company,
            "job_url": j.job_url,
            "description": j.description or "",
            "score": j.match_score or 0,
        }

    docs = generate_documents(job["id"])
    with session_scope() as db:
        application = db.get(Application, app_id)
        application.resume_path = docs["resume_path"]
        application.cover_letter_path = docs["cover_letter_path"]

    outcome, info = "unconfirmed", []
    autopilot = False

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        try:
            page.goto(job["job_url"], timeout=45000)
            page.wait_for_timeout(3000)
            _click_first(page, APPLY_TEXTS)

            stop = _stop_outcome(handle_block(page, app_id, job))
            if stop:
                outcome, info = stop, ["CAPTCHA/OTP/login"]
                return outcome

            files = page.locator("input[type=file]")
            if files.count() > 0:
                files.first.set_input_files(docs["resume_path"])
                page.wait_for_timeout(1500)

            result = fill_form(page, job)
            print(
                f"[worker] bhari: {len(result['filled'])}, "
                f"jawab nahi mila: {result['unresolved']}"
            )

            if result["unresolved"]:
                outcome, info = "needs_user", result["unresolved"]
                return outcome

            stop = _stop_outcome(handle_block(page, app_id, job))
            if stop:
                outcome, info = stop, ["CAPTCHA/OTP/login"]
                return outcome

            profile = load_profile()
            resume_text = get_latest_resume()["raw_text"] or ""
            ok, why = autopilot_ok(job, result, resume_text, profile)
            autopilot = ok
            if config.AUTOPILOT_ENABLED and not ok:
                print(f"[worker] autopilot nahi, review mode: {why}")

            if config.REVIEW_BEFORE_SUBMIT and not autopilot:
                message = (
                    f"{job['title']} @ {job['company']}: browser mein form check karo. "
                    "Theek ho to Done dabao (submit hoga), warna Skip."
                )
                if config.AUTOPILOT_ENABLED:
                    message += f" (Autopilot is liye nahi chala: {why})"
                task_id = human_in_loop.create_task(
                    "question", message, app_id, email=True
                )
                res = human_in_loop.wait_for_task(
                    task_id, timeout=config.HUMAN_WAIT_MINUTES * 60
                )
                if res["status"] == "Timeout":
                    human_in_loop.cancel_task(task_id)
                    outcome, info = "waiting_user", ["form review"]
                    return outcome
                if res["status"] != "Done":
                    outcome = "cancelled"
                    return outcome

            _click_first(page, SUBMIT_TEXTS)
            page.wait_for_timeout(3000)

            after = handle_block(page, app_id, job)
            if after == "solved":
                _click_first(page, SUBMIT_TEXTS)
                page.wait_for_timeout(4000)
            elif _stop_outcome(after):
                outcome, info = _stop_outcome(after), ["CAPTCHA/OTP/login"]
                return outcome

            if any(w in _page_text(page) for w in SUCCESS_WORDS):
                outcome = "submitted"
                if autopilot:
                    info = ["autopilot"]
            page.screenshot(path=str(config.GENERATED_DIR / f"apply_{app_id}.png"))
            return outcome
        except Exception as e:
            print(f"[worker] browser error: {e}")
            return "unconfirmed"
        finally:
            try:
                browser.close()
            finally:
                _finish(app_id, job, outcome, info)


def _finish(app_id, job, outcome, info=None):
    name = f"{job['title']} @ {job['company']}"

    if outcome == "submitted":
        auto = "autopilot" in (info or [])
        tracker.update_status(
            app_id,
            "Applied",
            notes=(
                "Autopilot: submit hua, success message mila"
                if auto
                else "Career page: submit hua, success message mila"
            ),
        )
        screenshot = config.GENERATED_DIR / f"apply_{app_id}.png"
        notifications.notify(
            "info",
            f"{'Autopilot se apply' if auto else 'Apply'} ho gaya: {name}",
            f"{job['job_url']}\nScreenshot: {screenshot}",
            send_email=True,
        )
        return

    if outcome == "needs_user":
        fields = ", ".join(info or [])
        tracker.update_status(app_id, "NeedsUser", notes=f"Jawab nahi mila: {fields}")
        human_in_loop.create_task(
            "question",
            f"{job['title']} @ {job['company']}: form mein ye sawal aaye jinka jawab "
            f"profile mein nahi: {fields}. Jawab sikhao (tests.add_answer), phir requeue karo. "
            f"Ya link khud khol kar apply karo: {job['job_url']}",
            app_id,
            email=True,
        )
        return

    if outcome == "waiting_user":
        why = ", ".join(info or [])
        tracker.update_status(app_id, "NeedsUser", notes=f"User ka intezar khatam: {why}")
        human_in_loop.create_task(
            "question",
            f"{name}: {why} par aap {config.HUMAN_WAIT_MINUTES} minute mein nahi aaye, "
            f"isliye browser band kar diya. PC par aakar requeue karo ya link khud kholo: "
            f"{job['job_url']}",
            app_id,
            email=True,
        )
        return

    tracker.update_status(app_id, "Pending", notes=f"Career apply result: {outcome}")
    if outcome == "unconfirmed":
        human_in_loop.create_task(
            "question",
            f"{name}: apply confirm nahi hua. Link khud check karo: {job['job_url']}",
            app_id,
            email=True,
        )


def requeue_needs_user():
    """NeedsUser applications ko wapas Queued karta hai (jawab sikhane ke baad)."""
    with session_scope() as db:
        rows = db.query(Application).filter(Application.status == "NeedsUser").all()
        for application in rows:
            application.status = "Queued"
        return len(rows)


def run_worker(poll=15):
    print("[worker] chal raha hai. Band karne ke liye Ctrl+C.")
    warned = False
    while True:
        try:
            if not config.AUTO_APPLY_ENABLED:
                if not warned:
                    print("[worker] AUTO_APPLY_ENABLED=false, queue ruki hui hai.")
                    warned = True
            elif config.MAX_APPLICATIONS_PER_DAY - applied_today() <= 0:
                print("[worker] aaj ki daily limit poori.")
            else:
                app_id = _next_queued()
                if app_id:
                    print(f"[worker] application {app_id} shuru")
                    try:
                        result = process_application(app_id)
                    except Exception as e:
                        tracker.update_status(
                            app_id, "NeedsUser", notes=f"Worker error: {e}"
                        )
                        human_in_loop.create_task(
                            "question",
                            f"Application {app_id} mein error aaya: {str(e)[:200]}. "
                            "Check karke requeue karo.",
                            app_id,
                            email=True,
                        )
                        result = "error"
                    print("[worker] result:", result)
                    continue
        except Exception as e:
            print(f"[worker] error: {e}")
        time.sleep(poll)
