import re

from rapidfuzz import fuzz

from app.llm import generate_text
from app.services.job_matcher import get_latest_resume
from app.services.profile import load_profile

SELECTOR = (
    "input:not([type=hidden]):not([type=file]):not([type=checkbox]):not([type=radio])"
    ":not([type=submit]):not([type=button]), textarea, select"
)

NEVER_FILL = (
    r"cnic|national.?id|passport|ssn|social.?security|bank|account.?number|"
    r"password|card.?number|cvv|otp|verification.?code"
)
SENSITIVE = [
    (r"gender|\bsex\b", "gender"),
    (r"date.?of.?birth|\bdob\b|birth.?date", "date_of_birth"),
    (r"disabilit", "disability_status"),
]
SENSITIVE_OTHER = r"veteran|ethnic|\brace\b|religio|marital|convict|criminal|pregnan|caste"

FIELD_MAP = [
    (r"first.?name|given.?name", "first_name"),
    (r"last.?name|surname|family.?name", "last_name"),
    (r"full.?name|your.?name|^name$", "name"),
    (r"e-?mail", "email"),
    (r"phone|mobile|contact.?(no|number)|whatsapp", "phone"),
    (r"linkedin", "linkedin"),
    (r"github", "github"),
    (r"portfolio|website|personal.?site|\burl\b", "portfolio"),
    (r"salary|ctc|compensation|remuneration", "expected_salary"),
    (r"notice", "notice_period"),
    (r"available|start.?date|join|availability", "available_from"),
    (r"years?.*experience|experience.*years?|total.?experience", "years_experience"),
    (r"relocat", "willing_to_relocate"),
    (r"remote", "remote_ok"),
    (r"authori[sz]ation|eligible.*work|right.?to.?work|citizen", "work_authorization"),
    (r"city|location|where.*(live|based)", "city"),
    (r"country", "country"),
    (r"address", "address"),
    (r"current.*(status|position|role)|occupation", "current_status"),
    (r"language", "languages"),
]
FREE_TEXT_HINT = r"\?|why|describe|tell us|explain|cover letter|about yourself|motivat"
MAX_AI_ANSWERS = 4


def _values(profile):
    parts = profile.get("full_name", "").split()
    values = dict(profile)
    values["name"] = profile.get("full_name", "")
    values["first_name"] = " ".join(parts[:-1]) if len(parts) > 1 else (parts[0] if parts else "")
    values["last_name"] = parts[-1] if len(parts) > 1 else ""
    return values


def _label(page, el):
    el_id = el.get_attribute("id")
    if el_id:
        label = page.locator(f'label[for="{el_id}"]')
        if label.count() > 0:
            return label.first.inner_text().strip()
    wrapped_label = el.locator("xpath=ancestor::label")
    if wrapped_label.count() > 0:
        return wrapped_label.first.inner_text().strip()
    return (
        el.get_attribute("aria-label")
        or el.get_attribute("placeholder")
        or el.get_attribute("name")
        or "unknown field"
    )


def _is_required(el, label):
    return (
        el.get_attribute("required") is not None
        or el.get_attribute("aria-required") == "true"
        or label.strip().endswith("*")
    )


def _numeric(value):
    match = re.search(r"\d[\d,]*(?:\.\d+)?", value)
    return match.group(0).replace(",", "") if match else ""


def _pick_option(options, value):
    best, score = None, 0
    for option in options:
        if not option.strip() or option.lower().startswith("select"):
            continue
        option_score = fuzz.partial_ratio(value.lower(), option.lower())
        if option_score > score:
            best, score = option, option_score
    return best if score >= 85 else None


def _ai_answer(question, resume_text, profile, job):
    prompt = f"""
Answer this job application question for the candidate, in first person, 2-4 sentences.

STRICT RULES:
- Use ONLY facts from the resume and profile below. Never invent skills, experience, numbers or dates.
- If the question needs facts that are not there (salary, dates, personal situation, anything unknown), reply with exactly: UNKNOWN
- No exaggeration. Do not use words like "expert" or "extensive".

QUESTION: {question}
JOB: {job.get("title", "")} at {job.get("company", "")}

PROFILE: {profile}
RESUME:
{resume_text[:6000]}
"""
    answer = generate_text(prompt, temperature=0.3).strip()
    return "" if answer.upper() == "UNKNOWN" else answer


def _answer_for(label, attrs, tag, ftype, values, custom, resume_text, job, ai_count):
    """Return (value, source). An empty value means no answer is known."""
    if re.search(NEVER_FILL, attrs):
        return "", "never"

    for pattern, key in SENSITIVE:
        if re.search(pattern, attrs):
            return str(values.get(key, "")), "profile"
    if re.search(SENSITIVE_OTHER, attrs):
        return "", "sensitive"

    for question, answer in custom.items():
        if answer and fuzz.token_set_ratio(question.lower(), label.lower()) >= 85:
            return answer, "custom"

    for pattern, key in FIELD_MAP:
        if re.search(pattern, attrs):
            return str(values.get(key, "")), "profile"

    if (
        (tag == "textarea" or re.search(FREE_TEXT_HINT, label.lower()))
        and ai_count < MAX_AI_ANSWERS
    ):
        return _ai_answer(label, resume_text, values, job), "ai"
    return "", "unknown"


def fill_form(page, job, profile=None):
    """
    Fill known form values without submitting.

    Return {"filled": [(label, source)], "unresolved": [label, ...]}.
    """
    profile = profile or load_profile()
    values = _values(profile)
    custom_answers = profile.get("custom_answers", {}) or {}
    resume_text = get_latest_resume()["raw_text"] or ""

    filled, unresolved, ai_count = [], [], 0
    fields = page.locator(SELECTOR)

    for index in range(fields.count()):
        el = fields.nth(index)
        try:
            if not el.is_visible():
                continue
            tag = el.evaluate("e => e.tagName.toLowerCase()")
            ftype = (el.get_attribute("type") or "text").lower()
            if tag != "select" and el.input_value():
                continue

            original_label = _label(page, el)
            label = original_label.replace("*", "").strip() or "unknown field"
            required = _is_required(el, original_label)
            attrs = " ".join(
                (el.get_attribute(attribute) or "")
                for attribute in ("name", "id", "placeholder", "aria-label")
            ).lower()
            attrs += " " + label.lower()

            value, source = _answer_for(
                label,
                attrs,
                tag,
                ftype,
                values,
                custom_answers,
                resume_text,
                job,
                ai_count,
            )
            if source == "ai":
                ai_count += 1

            if value and ftype == "number":
                value = _numeric(value)
            if value and ftype == "date" and not re.match(r"\d{4}-\d{2}-\d{2}$", value):
                value = ""

            if not value:
                if required:
                    unresolved.append(label)
                continue

            if tag == "select":
                options = el.locator("option").all_inner_texts()
                choice = _pick_option(options, value)
                if not choice:
                    if required:
                        unresolved.append(label)
                    continue
                el.select_option(label=choice)
            else:
                el.fill(value)
            filled.append((label, source))
        except Exception as error:
            print(f"[form_filler] Could not process field {index}: {error}")
            try:
                if _is_required(el, _label(page, el)):
                    unresolved.append(_label(page, el).replace("*", "").strip())
            except Exception as label_error:
                print(f"[form_filler] Could not identify field {index}: {label_error}")

    boxes = page.locator("input[type=checkbox][required], input[type=radio][required]")
    seen = set()
    for index in range(boxes.count()):
        el = boxes.nth(index)
        try:
            if not el.is_visible() or el.is_checked():
                continue
            label = _label(page, el).replace("*", "").strip()
            key = el.get_attribute("name") or label
            if key not in seen:
                seen.add(key)
                unresolved.append(f"{label or key} (checkbox/option)")
        except Exception as error:
            print(f"[form_filler] Could not inspect required option {index}: {error}")

    return {"filled": filled, "unresolved": unresolved}
