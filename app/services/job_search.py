import re

import pandas as pd
from jobspy import scrape_jobs

from app import config
from app.database import session_scope
from app.models import Job


def _clean(value):
    """NaN / None ko khali string banata hai."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    return str(value).strip()


def search_jobs(
    search_term,
    location="",
    results_per_site=None,
    hours_old=72,
    sites=None,
    country="USA",
):
    """Multiple sites par jobs dhoondta hai. List of dicts return karta hai."""
    results = results_per_site or config.DEFAULT_RESULTS_PER_SITE
    sites = sites or config.JOB_SITES

    df = scrape_jobs(
        site_name=sites,
        search_term=search_term,
        google_search_term=f"{search_term} jobs near {location or country} since yesterday",
        location=location,
        results_wanted=results,
        hours_old=hours_old,
        country_indeed=country,
        linkedin_fetch_description=True,
        verbose=1,
    )

    if df is None or df.empty:
        return []

    jobs = []
    for _, row in df.iterrows():
        url = _clean(row.get("job_url"))
        if not url:
            continue
        jobs.append(
            {
                "title": _clean(row.get("title")),
                "company": _clean(row.get("company") or row.get("company_name")),
                "location": _clean(row.get("location")),
                "site": _clean(row.get("site")),
                "job_url": url,
                "description": _clean(row.get("description")),
            }
        )
    return jobs


def save_jobs(jobs):
    """Sirf nayi jobs save karta hai (same URL skip). Nayi jobs return karta hai."""
    new_jobs = []
    with session_scope() as db:
        for j in jobs:
            exists = db.query(Job).filter(Job.job_url == j["job_url"]).first()
            if exists:
                continue
            job = Job(**j)
            db.add(job)
            db.flush()
            new_jobs.append({**j, "id": job.id})
    return new_jobs


def search_and_save(search_term, location="", **kwargs):
    """Agent isi ko call karega: search -> save -> nayi jobs return."""
    found = search_jobs(search_term, location, **kwargs)
    new_jobs = save_jobs(found)
    return {"found": len(found), "new": len(new_jobs), "jobs": new_jobs}


def add_manual_job(title, company, job_url, description="", location=""):
    """Career page ki job khud add karta hai (site='manual')."""
    if not re.match(r"^https?://[^\s<>]+\.[^\s<>]+", job_url or ""):
        return {"error": "Job URL sahi nahi hai. Poora link likho (https://...)."}

    result = save_jobs(
        [
            {
                "title": title,
                "company": company,
                "location": location,
                "site": "manual",
                "job_url": job_url,
                "description": description,
            }
        ]
    )
    if not result:
        return {"error": "Ye job URL pehle se saved hai."}
    return {"job_id": result[0]["id"], "title": title, "company": company}
