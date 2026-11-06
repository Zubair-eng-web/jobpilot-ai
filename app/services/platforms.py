import json
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from bs4 import BeautifulSoup

from app import config

PLATFORMS_PATH = config.DATA_DIR / "platforms.json"
NAME_RE = re.compile(r"^[a-z0-9_-]{2,30}$")
DOMAIN_RE = re.compile(r"^(?:[a-z0-9-]+\.)+[a-z]{2,}$")
RATING_RE = re.compile(r"^(.*?)\s+\d\.\d\s*\u2605\s*(.*)$")
ALERT_PREFIX = "[Alert email snippet] "
MAX_TITLE = 250

DEFAULT_PLATFORMS = {
    "linkedin": {"senders": ["linkedin.com"], "link_domains": ["linkedin.com"], "must": []},
    "indeed": {"senders": ["indeed.com"], "link_domains": ["indeed.com"], "must": []},
    "glassdoor": {"senders": ["glassdoor.com"], "link_domains": ["glassdoor.com"], "must": []},
    "rozee": {"senders": ["rozee.pk"], "link_domains": ["rozee.pk"], "must": []},
    "mustakbil": {"senders": ["mustakbil.com"], "link_domains": ["mustakbil.com"], "must": []},
    "wellfound": {
        "senders": ["wellfound.com", "angel.co"],
        "link_domains": ["wellfound.com", "angel.co"],
        "must": [],
    },
    "remotive": {
        "senders": ["remotive.com", "remotive.io"],
        "link_domains": ["remotive.com", "remotive.io"],
        "must": [],
    },
}

# Ye hosts apne links ko opaque token mein chhupate hain, to unka path nahi parha ja sakta.
OPAQUE_HOSTS = ("cts.indeed.com", "links.wellfound.com", "go.onelink.me")

# Sirf host + path par check hota hai (query par nahi, wahan tracking words aam hote hain).
BAD_URL_WORDS = (
    "unsubscribe", "preferences", "settings", "privacy", "/terms", "/help", "/manage",
    "/feedback", "alerts", "/download", "play.google", "apps.apple", "facebook.com",
    "twitter.com", "instagram.com", "youtube.com", "mailto:", "tel:", "/legal",
    "/update", "/cancel", "/contact", "/about", "cookie", "accessibility",
    "/notification", "subscriptions.", "support.",
)
GENERIC_TEXT = {
    "view job", "see job", "apply now", "apply", "view", "see all jobs", "view all jobs",
    "see more jobs", "view more jobs", "see details", "view details", "learn more",
    "click here", "unsubscribe", "edit alert", "manage alerts", "open", "read more",
    "view in browser", "view email in browser", "view this email in your browser",
    "update preferences", "update your preferences", "email preferences",
    "privacy policy", "terms of service", "help center", "help centre", "contact us",
    "legal", "glassdoor", "indeed", "wellfound", "linkedin", "rozee", "rozee.pk",
    "mustakbil", "remotive", "create", "find jobs", "sign in", "sign up", "log in",
}
# Text mein ye hisse hon to link job nahi ("manage" akela nahi, kyunki "Manager" job hota hai)
BAD_TEXT_PARTS = (
    "unsubscribe", "preferences", "edit profile", "sign in", "bad match", "pause these",
    "in your browser", "in browser", "start your search", "blog", "privacy", "terms of",
    "help center", "help centre", "find jobs", "see more jobs", "view all jobs",
    "manage email", "manage this", "manage settings", "manage your", "create alert",
    "filter", "learn more",
)
TRACKING_PREFIXES = ("utm_", "trk", "track", "ref", "mid", "eid", "otp", "lipi")


def load_platforms():
    if not PLATFORMS_PATH.exists():
        PLATFORMS_PATH.write_text(json.dumps(DEFAULT_PLATFORMS, indent=2), encoding="utf-8")
    return json.loads(PLATFORMS_PATH.read_text(encoding="utf-8"))


def _save(platforms):
    PLATFORMS_PATH.write_text(json.dumps(platforms, indent=2), encoding="utf-8")


def _clean_domains(items):
    out = []
    for d in items or []:
        d = str(d).strip().lower().lstrip(".")
        if not DOMAIN_RE.match(d):
            raise ValueError(f"Domain sahi nahi: {d} (jaise rozee.pk likho, bina https:// ke)")
        if d not in out:
            out.append(d)
    return out


def add_platform(name, senders, link_domains=None, must=None):
    """Naya job platform add karta hai. senders = email bhejne wale domains."""
    name = (name or "").strip().lower()
    if not NAME_RE.match(name):
        raise ValueError("Naam 2-30 chhote huroof/digits/-/_ ka ho, jaise jobsite")
    senders = _clean_domains(senders)
    if not senders:
        raise ValueError("Kam az kam ek sender domain do")
    platforms = load_platforms()
    platforms[name] = {
        "senders": senders,
        "link_domains": _clean_domains(link_domains) or senders,
        "must": [str(m).lower() for m in (must or [])],
    }
    _save(platforms)
    return {name: platforms[name]}


def remove_platform(name):
    platforms = load_platforms()
    removed = platforms.pop((name or "").strip().lower(), None)
    if removed is not None:
        _save(platforms)
    return removed is not None


def list_platforms():
    return load_platforms()


def platform_for_sender(from_header):
    m = re.search(r"@([A-Za-z0-9.-]+)", from_header or "")
    host = m.group(1).lower() if m else ""
    for name, cfg in load_platforms().items():
        if any(host == s or host.endswith("." + s) for s in cfg["senders"]):
            return name
    return None


def canonical_url(url):
    """Tracking parts hata kar link saaf karta hai, taake same job do baar save na ho."""
    parts = urlsplit(url.strip())
    query = [
        (k, v) for k, v in parse_qsl(parts.query)
        if not k.lower().startswith(TRACKING_PREFIXES)
    ]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), ""))


def _host_ok(url, domains):
    host = (urlsplit(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in domains)


def judge_link(href, text, cfg):
    """'' ka matlab link job hai. Warna wajah (reject kyun hua)."""
    low = href.lower()
    if not low.startswith(("http://", "https://")):
        return "not-http"
    parts = urlsplit(href)
    host = (parts.hostname or "").lower()
    if not _host_ok(href, cfg["link_domains"]):
        return "domain"
    if host not in OPAQUE_HOSTS:
        bad = next((b for b in BAD_URL_WORDS if b in host + parts.path.lower()), None)
        if bad:
            return f"url-word:{bad}"
    if parts.path in ("", "/"):
        return "root-path"
    pl = parts.path.lower()
    if pl.rstrip("/") == "/jobs" or "-srch_" in pl:  # search results page, job nahi
        return "search-page"
    if cfg["must"] and not any(m in low for m in cfg["must"]):
        return "must"
    if len(text) < 6:
        return "text-short"
    if len(text) > MAX_TITLE:
        return "text-long"
    tl = text.lower()
    if tl in GENERIC_TEXT:
        return "text-generic"
    bad_t = next((b for b in BAD_TEXT_PARTS if b in tl), None)
    if bad_t:
        return f"text-bad:{bad_t}"
    if len(canonical_url(href)) > 1000:
        return "url-too-long"
    return ""


def explain_alert_html(html, platform):
    """Har link ka faisla (ok ya wajah). Diagnose aur parser dono yahi use karte hain."""
    cfg = load_platforms().get(platform)
    if not cfg:
        raise ValueError(f"Platform '{platform}' nahi mila")
    soup = BeautifulSoup(html or "", "html.parser")
    rows, seen = [], set()
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        text = " ".join(a.get_text(" ", strip=True).split())
        reason = judge_link(href, text, cfg)
        url = canonical_url(href) if href.lower().startswith(("http://", "https://")) else ""
        if not reason and url in seen:
            reason = "duplicate-url"
        if not reason:
            seen.add(url)
        rows.append({"ok": not reason, "reason": reason, "text": text,
                     "href": href, "url": url, "anchor": a})
    return rows


def parse_alert_html(html, platform):
    """Alert email ke HTML se job links nikalta hai. Return: list of job dicts."""
    jobs = []
    for r in explain_alert_html(html, platform):
        if not r["ok"]:
            continue
        title, company = r["text"], "Unknown"
        m = RATING_RE.match(title)  # Glassdoor: company, rating, star, title, city
        if m and m.group(1).strip() and m.group(2).strip():
            company, title = m.group(1).strip(), m.group(2).strip()
        a = r["anchor"]
        node = a.find_parent(["tr", "li"]) or a.find_parent("td") or a.parent
        snippet = " ".join(node.get_text(" ", strip=True).split())[:500] if node else ""
        jobs.append({
            "title": title[:300],
            "company": company[:300],
            "location": "",
            "site": platform,
            "job_url": r["url"],
            "description": ALERT_PREFIX + snippet,
        })
    return jobs


def job_key(url):
    """Job ki asli pehchan (tracking se alag): Glassdoor jobListingId ya Indeed jk."""
    p = urlsplit(url or '')
    host = (p.hostname or '').lower()
    q = dict(parse_qsl(p.query))
    if host.endswith('glassdoor.com') and q.get('jobListingId'):
        return ('glassdoor', q['jobListingId'])
    if host.endswith('indeed.com') and q.get('jk'):
        return ('indeed', q['jk'])
    return None


def safe_link(url):
    """Tracking codes ke bina saaf link (Glassdoor/Indeed). Baaki links ka query hata deta hai."""
    p = urlsplit(url or '')
    key = job_key(url)
    if key and key[0] == 'glassdoor':
        return 'https://www.glassdoor.com/job-listing/j?jl=' + key[1]
    if key and key[0] == 'indeed':
        return f'https://{p.hostname}/viewjob?jk=' + key[1]
    return urlunsplit((p.scheme, p.netloc, p.path, '', ''))
