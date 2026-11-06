import json
from pathlib import Path


def sub(text, old, new, label):
    if old not in text:
        raise SystemExit(f"Purani line nahi mili ({label}). Mujhe batao.")
    return text.replace(old, new, 1)


# 1) platforms.py: job_key (Glassdoor jobListingId / Indeed jk)
pp = Path("app/services/platforms.py")
pt = pp.read_text(encoding="utf-8")
if "def job_key" not in pt:
    pt = pt.rstrip("\n") + "\n" + "\n".join([
        "",
        "",
        "def job_key(url):",
        '    """Job ki asli pehchan (tracking se alag): Glassdoor jobListingId ya Indeed jk."""',
        "    p = urlsplit(url or '')",
        "    host = (p.hostname or '').lower()",
        "    q = dict(parse_qsl(p.query))",
        "    if host.endswith('glassdoor.com') and q.get('jobListingId'):",
        "        return ('glassdoor', q['jobListingId'])",
        "    if host.endswith('indeed.com') and q.get('jk'):",
        "        return ('indeed', q['jk'])",
        "    return None",
        "",
    ])
    pp.write_text(pt, encoding="utf-8")
    print("platforms.py: job_key add hua.")
else:
    print("platforms.py: pehle se laga hai.")

# 2) alert_reader.py
ap = Path("app/services/alert_reader.py")
t = ap.read_text(encoding="utf-8")
if "LOCATION_PLATFORMS" in t:
    print("alert_reader.py: pehle se laga hai.")
else:
    t = sub(t, "from app.services.platforms import parse_alert_html, platform_for_sender",
            "from app.services.platforms import job_key, parse_alert_html, platform_for_sender", "import")
    t = sub(t, "MAX_RATE = 30\n",
            "MAX_RATE = 30\nLOCATION_PLATFORMS = {\"glassdoor\", \"linkedin\", \"wellfound\"}  # global alerts: jagah check hoti hai\n",
            "constants")
    t = sub(t, "    from app.services.discovery import _title_ok, load_sources\n",
            "    from app.services.discovery import _has_word, _title_ok, load_sources\n", "discovery import")
    t = sub(t, "    src = load_sources()\n",
            "    src = load_sources()\n    places = [w for w in src.get(\"locations\", []) if w.lower() != \"global\"]\n", "places")
    t = sub(t, "    seen_urls, seen_titles = set(), set()\n",
            "    seen_urls, seen_titles, seen_ids = set(), set(), set()\n", "seen")
    t = sub(t, '{"emails": 0, "job_links": 0, "relevant": 0, "new": 0}',
            '{"emails": 0, "job_links": 0, "wrong_place": 0, "relevant": 0, "new": 0}', "stats")
    t = sub(t, """            st["relevant"] += 1
            key = (p, j["title"].lower())
            if j["job_url"] in seen_urls or key in seen_titles:
                continue
            seen_urls.add(j["job_url"])
            seen_titles.add(key)
            candidates.append(j)
""", """            if p in LOCATION_PLATFORMS and not _has_word(j["title"], places):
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
""", "loop")
    t = sub(t, """    urls, titles = _existing_keys()
    new = [j for j in candidates
           if j["job_url"] not in urls and (j["site"], j["title"].lower()) not in titles]
""", """    urls, titles = _existing_keys()
    known_ids = {k for k in (job_key(u) for u in urls) if k}
    new = [j for j in candidates
           if j["job_url"] not in urls
           and (j["site"], j["title"].lower()) not in titles
           and job_key(j["job_url"]) not in known_ids]
""", "new")
    ap.write_text(t, encoding="utf-8")
    print("alert_reader.py: duplicate aur jagah ka filter lag gaya.")

# 3) sources.json: Pakistan ke aur shehar
sp = Path("data/sources.json")
if sp.exists():
    s = json.loads(sp.read_text(encoding="utf-8-sig"))
    locs = s.setdefault("locations", [])
    added = [w for w in ("rawalpindi", "faisalabad", "multan", "peshawar") if w not in locs]
    locs.extend(added)
    sp.write_text(json.dumps(s, indent=2), encoding="utf-8")
    print("sources.json locations mein add:", added or "kuch nahi (pehle se the)")
