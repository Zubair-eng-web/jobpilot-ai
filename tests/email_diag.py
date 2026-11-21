"""Email diagnostic. Usage: python -m tests.email_diag [count] [smtp]"""
import email
import imaplib
import importlib
import inspect
import os
import pkgutil
import socket
import sys
from email.header import decode_header, make_header
from pathlib import Path

env_file = Path(".env")
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

count = 20
do_smtp = False
for a in sys.argv[1:]:
    if a.isdigit():
        count = int(a)
    if a.lower() == "smtp":
        do_smtp = True


def safe(s, n=60):
    return str(s).encode("ascii", "replace").decode("ascii")[:n]


def dec_header(v):
    try:
        return str(make_header(decode_header(v or "")))
    except Exception as e:
        return "<HEADER-DECODE-ERROR " + type(e).__name__ + ">"


def body_check(msg):
    problems = []
    parts = 0
    for part in msg.walk():
        if part.get_content_type() in ("text/plain", "text/html"):
            parts += 1
            try:
                payload = part.get_payload(decode=True) or b""
                payload.decode(part.get_content_charset() or "utf-8", errors="strict")
            except LookupError:
                problems.append("UNKNOWN_CHARSET:" + str(part.get_content_charset()))
            except UnicodeDecodeError:
                problems.append("BAD_BYTES:" + str(part.get_content_charset()))
            except Exception as e:
                problems.append(type(e).__name__)
    return parts, problems


def imap_test(n):
    host = os.getenv("IMAP_HOST")
    user = os.getenv("IMAP_USER")
    pw = os.getenv("IMAP_PASSWORD")
    port = int(os.getenv("IMAP_PORT") or 993)
    if not (host and user and pw):
        print("[FAIL] IMAP_HOST / IMAP_USER / IMAP_PASSWORD missing in .env")
        return
    try:
        M = imaplib.IMAP4_SSL(host, port, timeout=20)
    except socket.gaierror:
        print("[FAIL] IMAP host not found, check IMAP_HOST")
        return
    except OSError as e:
        print("[FAIL] cannot connect:", type(e).__name__, safe(e, 100))
        return
    try:
        M.login(user, pw)
    except imaplib.IMAP4.error as e:
        print("[FAIL] login refused:", safe(e, 120))
        print("       Hint: Gmail needs an App Password (2-step verification) and IMAP enabled.")
        return
    print("[OK] IMAP login")
    M.select("INBOX", readonly=True)
    typ, data = M.search(None, "ALL")
    ids = data[0].split()[-n:]
    print("Inbox check, last", len(ids), "emails (read-only, nothing is marked as read):")
    ok = 0
    for i in reversed(ids):
        try:
            typ, d = M.fetch(i, "(BODY.PEEK[])")
            raw = d[0][1]
            msg = email.message_from_bytes(raw)
            subj = dec_header(msg.get("Subject"))
            frm = dec_header(msg.get("From"))
            dom = frm.split("@")[-1].strip("> ")[:30] if "@" in frm else "?"
            parts, problems = body_check(msg)
            flags = list(problems)
            if any(ord(c) > 127 for c in subj):
                flags.append("NON_ASCII_SUBJECT")
            bad = bool(problems) or "HEADER-DECODE-ERROR" in subj
            if not bad:
                ok += 1
            print(("[ERR] " if bad else "[OK]  ") + "#" + i.decode() + " from=@" + safe(dom, 30) +
                  " subj=" + safe(subj) + " size=" + str(len(raw)) + " parts=" + str(parts) + " " + " ".join(flags))
        except Exception as e:
            print("[ERR] #" + i.decode() + " " + type(e).__name__ + ": " + safe(e, 100))
    print("Parsed OK:", ok, "/", len(ids))
    try:
        M.logout()
    except Exception:
        pass


def smtp_test():
    import smtplib
    from email.message import EmailMessage
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT") or 587)
    user = os.getenv("SMTP_USER")
    pw = os.getenv("SMTP_PASSWORD")
    to = os.getenv("NOTIFY_EMAIL_TO") or user
    if not (host and user and pw and to):
        print("[SKIP] SMTP settings missing in .env")
        return
    msg = EmailMessage()
    msg["Subject"] = "JobPilot SMTP test"
    msg["From"] = user
    msg["To"] = to
    msg.set_content("SMTP test OK.")
    try:
        if port == 465:
            s = smtplib.SMTP_SSL(host, port, timeout=20)
        else:
            s = smtplib.SMTP(host, port, timeout=20)
            s.starttls()
        s.login(user, pw)
        s.send_message(msg)
        s.quit()
        print("[OK] test email sent to", to)
    except Exception as e:
        print("[FAIL] SMTP:", type(e).__name__, safe(e, 150))


def discover():
    try:
        import app.services as svc
    except Exception as e:
        print("cannot import app.services:", type(e).__name__, safe(e, 100))
        return
    for m in pkgutil.iter_modules(svc.__path__):
        if any(k in m.name.lower() for k in ("mail", "imap", "alert", "monitor", "notif")):
            try:
                mod = importlib.import_module("app.services." + m.name)
                funcs = [n for n, o in inspect.getmembers(mod, inspect.isfunction)
                         if o.__module__ == mod.__name__ and not n.startswith("_")]
                print("app/services/" + m.name + ".py ->", ", ".join(funcs))
            except Exception as e:
                print("app/services/" + m.name, "IMPORT ERROR:", type(e).__name__, safe(e, 100))


print("== IMAP ==")
imap_test(count)
print("\n== SMTP ==")
if do_smtp:
    smtp_test()
else:
    print("(skipped; run: python -m tests.email_diag 20 smtp)")
print("\n== email-related functions in app/services ==")
discover()
