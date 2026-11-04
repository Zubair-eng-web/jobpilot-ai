import re

from rapidfuzz import fuzz

from app.database import session_scope
from app.models import Application, Job

SIMILARITY_THRESHOLD = 90  # title aur company dono ka match % (0-100)


ABBREVIATIONS = {
    "dev": "developer",
    "sr": "senior",
    "jr": "junior",
    "eng": "engineer",
    "mgr": "manager",
}


def _normalize(text):
    """Lowercase, symbols, short forms aur common company suffix theek karta hai."""
    text = (text or "").lower()
    text = re.sub(r"[^a-z0-9 ]", " ", text)
    text = re.sub(
        r"\b(pvt|private|ltd|limited|llc|inc|incorporated|corp|corporation|co|company|technologies|technology)\b",
        "",
        text,
    )
    words = [ABBREVIATIONS.get(w, w) for w in text.split()]
    return " ".join(words)


def is_duplicate(title, company, job_url=""):
    """
    True return karta hai agar is job par pehle se Application bani hui hai
    (same URL ya milti-julti title + company).
    """
    norm_title = _normalize(title)
    norm_company = _normalize(company)

    with session_scope() as db:
        applied = (
            db.query(Job)
            .join(Application, Application.job_id == Job.id)
            .all()
        )

        for j in applied:
            if job_url and j.job_url == job_url:
                return True

            title_score = fuzz.token_sort_ratio(norm_title, _normalize(j.title))
            company_score = fuzz.ratio(norm_company, _normalize(j.company))
            if (
                title_score >= SIMILARITY_THRESHOLD
                and company_score >= SIMILARITY_THRESHOLD
            ):
                return True

    return False


def filter_duplicates(jobs):
    """
    Jobs ki list leta hai (dicts: title, company, job_url).
    Sirf wo return karta hai jin par pehle apply nahi hua,
    aur list ke andar ke duplicates bhi hata deta hai.
    """
    unique = []
    seen = []  # (title, company) is list ke andar ke duplicates ke liye

    for job in jobs:
        if is_duplicate(job["title"], job["company"], job.get("job_url", "")):
            continue

        key = (_normalize(job["title"]), _normalize(job["company"]))
        same_in_list = any(
            fuzz.token_sort_ratio(key[0], s[0]) >= SIMILARITY_THRESHOLD
            and fuzz.ratio(key[1], s[1]) >= SIMILARITY_THRESHOLD
            for s in seen
        )
        if same_in_list:
            continue

        seen.append(key)
        unique.append(job)

    return unique