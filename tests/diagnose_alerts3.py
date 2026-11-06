import email
import imaplib
import os
from collections import Counter
from email.header import decode_header
from urllib.parse import urlsplit

from app import config  # .env load
from app.services.platforms import explain_alert_html, platform_for_sender

PER_PLATFORM = 2


def dec(v):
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


def html_of(msg):
    for part in msg.walk():
        if part.get_content_type() == "text/html":
            payload = part.get_payload(decode=True)
            if payload:
                try:
                    return payload.decode(part.get_content_charset() or "utf-8", errors="ignore")
                except LookupError:
                    return payload.decode("utf-8", errors="ignore")
    return ""


with imaplib.IMAP4_SSL(os.getenv("IMAP_HOST")) as m:
    m.login(os.getenv("IMAP_USER"), os.getenv("IMAP_PASSWORD"))
    m.select("INBOX", readonly=True)
    _, data = m.search(None, "ALL")
    ids = list(reversed(data[0].split()[-200:]))

    counts, shown = Counter(), 0
    for i in ids:
        _, h = m.fetch(i, "(BODY.PEEK[HEADER.FIELDS (FROM)])")
        sender = dec(email.message_from_bytes(h[0][1]).get("From"))
        platform = platform_for_sender(sender)
        if not platform or counts[platform] >= PER_PLATFORM:
            continue
        counts[platform] += 1

        _, full = m.fetch(i, "(BODY.PEEK[])")
        msg = email.message_from_bytes(full[0][1])
        rows = explain_alert_html(html_of(msg), platform)

        print(f"\n=== {platform} | {dec(msg.get('Subject'))[:60]} ===")
        print("Job links:", sum(1 for r in rows if r["ok"]), "| kul links:", len(rows))
        seen = set()
        for r in rows:
            if not r["href"].lower().startswith("http"):
                continue
            p = urlsplit(r["href"])
            text = (r["text"][:45] or "(image/khali)")
            key = (p.hostname, p.path[:10], text, r["reason"])
            if key in seen:
                continue
            seen.add(key)
            if len(seen) > 30:
                break
            label = "[JOB]" if r["ok"] else r["reason"]
            print(f"  {label:<22} {p.hostname}{p.path[:10]} | {text}")
        shown += 1

print("\nPlatform emails dekhi:", shown, "| platform-wise:", dict(counts))
