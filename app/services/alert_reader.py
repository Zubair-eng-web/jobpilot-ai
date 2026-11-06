import email
import imaplib
import os
import re
from datetime import datetime, timedelta
from email.header import decode_header

from app.database import session_scope
from app.models import Job
from app.services import notifications
from app.services.platforms import job_key, parse_alert_html, platform_for_sender

ALERT_UNSCORED = -1  # alert se aayi job: asli score nahi, match_jobs ise nahi chhota
MAX_SCAN = 150
MAX_NOTIFY = 15
MAX_RATE = 30
LOCATION_PLATFORMS = {"glassdoor", "linkedin", "wellfound"}  # global alerts: jagah check hoti hai
FIT_ORDER = {"high": 0, "medium": 1, "low": 2}
SUBJECT_ONLY = {"wellfound": re.compile(r"^\s*new jobs?\s*:", re.I)}


def _dec(v):
    out = ""
    for t, enc in decode_header(v or ""):
        if isinstance(t, bytes):
            try:
                out += t.decode(enc or "utf-8", errors="ignore")
            except LookupError:
                out += t.decode("utf-8", errors="ignore")
        else:
            out += t
    return out


def _html_of(msg):
    for part in msg.walk():
        if part.get_content_type() == "text/html":
            payload = part.get_payload(decode=True)
            if payload:
                try:
                    return payload.decode(part.get_content_charset() or "utf-8", errors="ignore")
                except LookupError:
                    return payload.decode("utf-8", errors="ignore")
    return ""


def fetch_platform_emails(since_days=3, limit=40):
    """Gmail (readonly) se platforms ki alert emails laata hai. Emails read mark nahi hoti."""
    host, user, pw = os.getenv("IMAP_HOST"), os.getenv("IMAP_USER"), os.getenv("IMAP_PASSWORD")
    if not (host and user and pw):
        raise ValueError(".env mein IMAP_HOST, IMAP_USER, IMAP_PASSWORD set karo")
    since = (datetime.now() - timedelta(days=since_days)).strftime("%d-%b-%Y")
    out = []
    with imaplib.IMAP4_SSL(host) as m:
        m.login(user, pw)
        m.select("INBOX", readonly=True)
        _, data = m.search(None, f'(SINCE "{since}")')
        for i in list(reversed(data[0].split()))[:MAX_SCAN]:
            if len(out) >= limit:
                break
            _, h = m.fetch(i, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT)])")
            hdr = email.message_from_bytes(h[0][1])
            platform = platform_for_sender(_dec(hdr.get("From")))
            if not platform:
                continue
            _, full = m.fetch(i, "(BODY.PEEK[])")
            msg = email.message_from_bytes(full[0][1])
            out.append({"platform": platform, "subject": _dec(hdr.get("Subject")),
                        "html": _html_of(msg)})
    return out


def _existing_keys():
    with session_scope() as db:
        rows = db.query(Job.job_url, Job.site, Job.title).all()
    return {r[0] for r in rows}, {(r[1], (r[2] or "").lower()) for r in rows}


def rough_relevance(jobs):
    """Sirf title se High/Medium/Low (rough). Ek hi Gemini call. Fail ho to {}."""
    jobs = jobs[:MAX_RATE]
    if not jobs:
        return {}
    try:
        from app.llm import generate_json
        from app.services.job_matcher import get_latest_resume

        r = get_latest_resume()
        lines = "\n".join(f"{i}. {j['title']}" for i, j in enumerate(jobs))
        prompt = f"""
Rate how well each job TITLE fits this candidate. Return JSON:
{{"ratings": [{{"i": 0, "fit": "high"}}, ...]}} where fit is "high", "medium" or "low".

RULES:
- Judge from the title only. This is a rough guess.
- Senior, lead, manager, head, director and principal titles are "low" unless the candidate's experience says otherwise.
- Use only the candidate facts below.

CANDIDATE skills: {r["skills"]}
experience: {r["experience"]}
education: {r["education"]}

TITLES:
{lines}
"""
        data = generate_json(prompt, system_instruction="You rate job titles cautiously. Return only valid JSON.")
        out = {}
        for item in data.get("ratings", []):
            fit = str(item.get("fit", "")).lower()
            if fit in FIT_ORDER and isinstance(item.get("i"), int):
                out[item["i"]] = fit
        return out
    except Exception as e:
        print(f"[alerts] relevance skip: {str(e)[:100]}")
        return {}


def _format(new, ratings, subject_only):
    order = sorted(range(len(new)), key=lambda i: FIT_ORDER.get(ratings.get(i), 3))
    lines = []
    for i in order[:MAX_NOTIFY]:
        j = new[i]
        tag = ratings[i].capitalize() if ratings.get(i) else "?"
        lines.append(f"- [{tag}] {j['title']} ({j['site']})")
        lines.append(f"  {j['job_url']}")
    if len(new) > MAX_NOTIFY:
        lines.append(f"... aur {len(new) - MAX_NOTIFY} jobs (list_alert_jobs se dekho)")
    if subject_only:
        lines += ["", "Ye emails khud kholo (job ka link email mein image ke andar hai):"]
        lines += [f"- {s}" for s in subject_only]
    lines += ["", "Ye rough relevance hai (sirf title se). Asli score ke liye job ka asli page",
              "kholo aur Chrome button dabao. Indeed/Wellfound ke links tracking redirect hain,",
              "inhe aap khud kholo."]
    return "\n".join(lines)


def process_emails(emails, dry_run=False, use_ai=True):
    """Emails se jobs nikalta hai, title filter lagata hai, nayi jobs save aur notify karta hai."""
    from app.services.discovery import _has_word, _title_ok, load_sources
    from app.services.job_search import save_jobs

    src = load_sources()
    places = [w for w in src.get("locations", []) if w.lower() != "global"]
    stats, subject_only, candidates = {}, [], []
    seen_urls, seen_titles, seen_ids = set(), set(), set()

    for e in emails:
        p = e["platform"]
        st = stats.setdefault(p, {"emails": 0, "job_links": 0, "wrong_place": 0, "relevant": 0, "new": 0})
        st["emails"] += 1
        jobs = parse_alert_html(e["html"], p)
        st["job_links"] += len(jobs)
        if not jobs and p in SUBJECT_ONLY and SUBJECT_ONLY[p].match(e["subject"] or ""):
            subject_only.append(f"{p}: {e['subject'][:120]}")
        for j in jobs:
            if not _title_ok(j["title"], src):
                continue
            if p in LOCATION_PLATFORMS and not _has_word(j["title"], places):
                st["wrong_place"] += 1
                continue
            st["relevant"] += 1
            key = (p, j["title"].lower())
            jk = job_key(j["job_url"])
            if j["job_url"] in seen_urls or key in seen_titles or (jk and jk in seen_ids):
                continue
            seen_urls.add(j["job_url"])
            seen_titles.add(key)
            if jk:
                seen_ids.add(jk)
            candidates.append(j)

    urls, titles = _existing_keys()
    known_ids = {k for k in (job_key(u) for u in urls) if k}
    new = [j for j in candidates
           if j["job_url"] not in urls
           and (j["site"], j["title"].lower()) not in titles
           and job_key(j["job_url"]) not in known_ids]
    for j in new:
        stats[j["site"]]["new"] += 1

    ratings = rough_relevance(new) if (use_ai and new) else {}
    text = _format(new, ratings, subject_only) if (new or subject_only) else ""
    result = {"stats": stats, "new": len(new), "subject_only": subject_only,
              "text": text, "saved": False, "notified": False,
              "titles": [f"{j['site']}: {j['title'][:90]}" for j in new]}
    if dry_run or not (new or subject_only):
        return result

    if new:
        save_jobs([{**j, "match_score": ALERT_UNSCORED} for j in new])
        result["saved"] = True
    notifications.notify("new_jobs", f"{len(new)} nayi alert jobs (rough relevance)",
                         text, send_email=True)
    result["notified"] = True
    return result


def run_alert_reader(since_days=3, dry_run=True, use_ai=True):
    return process_emails(fetch_platform_emails(since_days), dry_run=dry_run, use_ai=use_ai)


def list_alert_jobs(limit=20):
    """Alert emails se aayi jobs (jinka asli score nahi nikla)."""
    with session_scope() as db:
        rows = (db.query(Job).filter(Job.match_score == ALERT_UNSCORED)
                .order_by(Job.id.desc()).limit(limit).all())
        return [{"job_id": j.id, "title": j.title, "company": j.company,
                 "site": j.site, "url": j.job_url} for j in rows]
