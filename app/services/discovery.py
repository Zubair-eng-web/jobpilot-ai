import html
import json
import os
import re

import requests
from bs4 import BeautifulSoup

from app import config
from app.services.job_search import save_jobs

SOURCES_PATH = config.DATA_DIR / "sources.json"
HEADERS = {"User-Agent": "JobPilot-FYP/1.0 (personal job search)"}
MAX_NEW_PER_RUN = int(os.getenv("MAX_NEW_PER_RUN", "25"))

DEFAULT_SOURCES = {
    "keywords": [
        "intern",
        "internship",
        "junior",
        "frontend",
        "front-end",
        "react",
        "web developer",
        "full stack",
        "fullstack",
        "node",
        "ai engineer",
    ],
    "exclude": [
        "senior",
        "lead",
        "principal",
        "staff",
        "manager",
        "director",
        "head of",
    ],
    "locations": [
        "remote",
        "pakistan",
        "karachi",
        "lahore",
        "islamabad",
        "larkana",
        "hyderabad",
    ],
    "greenhouse": [],
    "lever": [],
    "remotive_search": ["react", "frontend"],
    "google_queries": [],
}


def load_sources():
    if not SOURCES_PATH.exists():
        SOURCES_PATH.write_text(
            json.dumps(DEFAULT_SOURCES, indent=2),
            encoding="utf-8",
        )
    data = json.loads(SOURCES_PATH.read_text(encoding="utf-8"))
    return {**DEFAULT_SOURCES, **data}


def _clean_html(text):
    """HTML (ya escaped HTML) ko saaf plain text banata hai."""
    text = html.unescape(text or "")
    return BeautifulSoup(text, "html.parser").get_text(" ", strip=True)


def _has_word(text, words):
    """Hyphen aur space ek jaise: 'Full-Stack' == 'full stack'."""
    text = (text or "").lower().replace("-", " ")
    return any(
        re.search(r"\b" + re.escape(word.lower().replace("-", " ")) + r"\b", text)
        for word in words
    )


def _title_ok(title, src):
    return _has_word(title, src["keywords"]) and not _has_word(title, src["exclude"])


def _loc_ok(location, src):
    location = (location or "").lower()
    if not location.strip():
        return True
    return any(place.lower() in location for place in src["locations"])


def _job(title, company, location, site, url, description):
    return {
        "title": (title or "").strip(),
        "company": (company or "").strip(),
        "location": (location or "").strip(),
        "site": site,
        "job_url": (url or "").strip(),
        "description": _clean_html(description)[:8000],
    }


def _greenhouse(token):
    response = requests.get(
        f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true",
        headers=HEADERS,
        timeout=20,
    )
    response.raise_for_status()
    return [
        _job(
            job.get("title"),
            job.get("company_name") or token,
            (job.get("location") or {}).get("name", ""),
            "greenhouse",
            job.get("absolute_url"),
            job.get("content"),
        )
        for job in response.json().get("jobs", [])
    ]


def _lever(slug):
    response = requests.get(
        f"https://api.lever.co/v0/postings/{slug}?mode=json",
        headers=HEADERS,
        timeout=20,
    )
    response.raise_for_status()
    return [
        _job(
            job.get("text"),
            slug,
            (job.get("categories") or {}).get("location", ""),
            "lever",
            job.get("hostedUrl"),
            job.get("descriptionPlain") or job.get("description"),
        )
        for job in response.json()
    ]


def _remotive(term):
    response = requests.get(
        "https://remotive.com/api/remote-jobs",
        params={"search": term, "limit": 20},
        headers=HEADERS,
        timeout=20,
    )
    response.raise_for_status()
    return [
        _job(
            job.get("title"),
            job.get("company_name"),
            job.get("candidate_required_location"),
            "remotive",
            job.get("url"),
            job.get("description"),
        )
        for job in response.json().get("jobs", [])
    ]


def _google_cse(query):
    key, cx = os.getenv("GOOGLE_CSE_KEY"), os.getenv("GOOGLE_CSE_CX")
    if not (key and cx):
        raise ValueError("GOOGLE_CSE_KEY / GOOGLE_CSE_CX .env mein set nahi")
    response = requests.get(
        "https://www.googleapis.com/customsearch/v1",
        params={"key": key, "cx": cx, "q": query, "num": 10},
        timeout=20,
    )
    response.raise_for_status()
    blocked = ("indeed.", "linkedin.", "glassdoor.")
    return [
        _job(
            item.get("title"),
            item.get("displayLink"),
            "",
            "google_cse",
            item.get("link"),
            item.get("snippet"),
        )
        for item in response.json().get("items", [])
        if not any(domain in item.get("link", "") for domain in blocked)
    ]


def discover_all(dry_run=False):
    """Saare sources se jobs laata hai, filter karta hai, nayi jobs save karta hai."""
    sources = load_sources()
    plan = (
        [("greenhouse", token, _greenhouse) for token in sources["greenhouse"]]
        + [("lever", slug, _lever) for slug in sources["lever"]]
        + [
            ("remotive", term, _remotive)
            for term in sources["remotive_search"]
        ]
        + [
            ("google_cse", query, _google_cse)
            for query in sources["google_queries"]
        ]
    )

    report, matched = {}, []
    for site, argument, fetch_jobs in plan:
        name = f"{site}:{argument}"
        try:
            jobs = fetch_jobs(argument)
        except Exception as error:
            report[name] = {"error": str(error)[:120]}
            continue
        accepted = [
            job
            for job in jobs
            if job["job_url"]
            and _title_ok(job["title"], sources)
            and (site == "google_cse" or _loc_ok(job["location"], sources))
        ]
        report[name] = {"found": len(jobs), "matched": len(accepted)}
        matched.extend(accepted)

    unique = list({job["job_url"]: job for job in matched}.values())
    result = {"sources": report, "matched_total": len(unique)}

    if dry_run:
        result["sample"] = [
            f"{job['title']} @ {job['company']} ({job['site']})"
            for job in unique[:10]
        ]
        return result

    new_jobs = save_jobs(unique[:MAX_NEW_PER_RUN])
    result["new"] = len(new_jobs)
    return result


_LEVER = re.compile(r"https?://jobs\.lever\.co/([A-Za-z0-9_.-]+)", re.I)
_GH = re.compile(r"https?://(?:job-)?boards\.greenhouse\.io/([A-Za-z0-9_.-]+)", re.I)
MAX_SOURCES = 60

DEFAULT_SOURCE_QUERIES = [
    "site:jobs.lever.co frontend intern",
    "site:jobs.lever.co junior react developer",
    "site:jobs.lever.co remote junior developer",
    "site:boards.greenhouse.io junior frontend developer",
    "site:boards.greenhouse.io react intern",
    "site:job-boards.greenhouse.io software intern",
]


def extract_source(url):
    """Job link se (kind, slug) nikalta hai. Na mile to None."""
    url = url or ""
    m = _LEVER.match(url)
    if m:
        return ("lever", m.group(1).lower())
    m = _GH.match(url)
    if m:
        slug = m.group(1).lower()
        if slug == "embed":
            f = re.search(r"[?&]for=([A-Za-z0-9_.-]+)", url)
            return ("greenhouse", f.group(1).lower()) if f else None
        return ("greenhouse", slug)
    return None


def save_sources(src):
    SOURCES_PATH.write_text(json.dumps(src, indent=2), encoding="utf-8")


def _cse_items(query, start=1):
    key, cx = os.getenv("GOOGLE_CSE_KEY"), os.getenv("GOOGLE_CSE_CX")
    if not (key and cx):
        raise ValueError("GOOGLE_CSE_KEY / GOOGLE_CSE_CX .env mein set nahi")
    r = requests.get(
        "https://www.googleapis.com/customsearch/v1",
        params={"key": key, "cx": cx, "q": query, "num": 10, "start": start},
        timeout=20,
    )
    r.raise_for_status()
    return r.json().get("items", [])


def _validate_and_add(candidates, src, max_new):
    """Har candidate ko asli API se check karta hai; jis board par jobs hon wahi add hota hai."""
    added = []
    for kind, slug in candidates:
        if len(added) >= max_new or len(src["lever"]) + len(src["greenhouse"]) >= MAX_SOURCES:
            break
        try:
            jobs = (_lever if kind == "lever" else _greenhouse)(slug)
        except Exception:
            continue
        if jobs:
            src[kind].append(slug)
            added.append(f"{kind}:{slug} ({len(jobs)} jobs)")
    return added


def discover_sources(dry_run=False, max_new=10):
    """Google CSE se nayi Lever/Greenhouse companies dhoondta hai aur sources.json mein daalta hai."""
    src = load_sources()
    known = {("lever", s.lower()) for s in src["lever"]} | {
        ("greenhouse", s.lower()) for s in src["greenhouse"]
    }
    queries = src.get("source_queries") or DEFAULT_SOURCE_QUERIES

    candidates, errors = [], []
    for q in queries:
        for start in (1, 11):
            try:
                items = _cse_items(q, start)
            except Exception as e:
                errors.append(f"{q[:35]}: {str(e)[:80]}")
                break
            for it in items:
                ex = extract_source(it.get("link", ""))
                if ex and ex not in known and ex not in candidates:
                    candidates.append(ex)

    result = {"candidates": len(candidates), "errors": errors[:3]}
    if dry_run:
        result["sample"] = [f"{k}:{s}" for k, s in candidates[:15]]
        return result

    added = _validate_and_add(candidates, src, max_new)
    if added:
        save_sources(src)
    result["added"] = added
    return result


def add_sources_from_links(links):
    """Fallback: koi bhi job links paste karo, slug khud nikal kar validate aur save hota hai."""
    src = load_sources()
    known = {("lever", s.lower()) for s in src["lever"]} | {
        ("greenhouse", s.lower()) for s in src["greenhouse"]
    }
    cands = []
    for link in links:
        ex = extract_source(link)
        if ex and ex not in known and ex not in cands:
            cands.append(ex)
    added = _validate_and_add(cands, src, max_new=len(cands))
    if added:
        save_sources(src)
    return {"links": len(links), "recognized": len(cands), "added": added}
