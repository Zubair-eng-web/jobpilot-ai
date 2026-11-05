import email
import imaplib
import os
from email.header import decode_header

from app import config  # .env load

PLATFORMS = ("linkedin", "indeed", "glassdoor", "rozee", "mustakbil", "wellfound", "angel.co", "remotive")


def dec(v):
    out = ""
    for t, enc in decode_header(v or ""):
        out += t.decode(enc or "utf-8", errors="ignore") if isinstance(t, bytes) else t
    return out


with imaplib.IMAP4_SSL(os.getenv("IMAP_HOST")) as m:
    m.login(os.getenv("IMAP_USER"), os.getenv("IMAP_PASSWORD"))
    m.select("INBOX", readonly=True)
    _, data = m.search(None, "ALL")
    ids = data[0].split()[-60:]
    shown = 0
    for i in reversed(ids):
        _, d = m.fetch(i, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT)])")
        msg = email.message_from_bytes(d[0][1])
        sender, subject = dec(msg.get("From")), dec(msg.get("Subject"))
        if any(p in sender.lower() for p in PLATFORMS):
            print("-", sender[:60], "|", subject[:70])
            shown += 1
    print("\nPlatform emails mili:", shown)
