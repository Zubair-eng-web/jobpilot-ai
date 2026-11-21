"""Offline tests for email_monitor (no Gemini, no IMAP, no real data touched)."""
import email
import sys
import tempfile
from pathlib import Path

from app.services import email_monitor as em

results = []


def check(name, cond):
    ok = bool(cond)
    results.append(ok)
    print(("[OK]   " if ok else "[FAIL] ") + name)


check("bank mail is blocked", em._blocked("NayaPay <no-reply@nayapay.com>", "You spent Rs. 80"))
check("glassdoor alert is blocked", em._blocked("Glassdoor <noreply@glassdoor.com>", "Dev at X and 10 more jobs"))
check("indeed job alert is blocked", em._blocked("Indeed <a@jobalert.indeed.com>", "Dev at X. 11 more jobs"))
check("social mail is blocked", em._blocked("Pinterest <x@discover.pinterest.com>", "this was meant for you"))
check("alert-style subject is blocked", em._blocked("Someone <a@example.com>", "New jobs in Karachi. Apply Now."))
check("recruiter mail is not blocked", not em._blocked("Acme HR <jobs@acme.com>", "Your application to Acme"))
check("rejection wording is job mail", em._looks_like_job_mail("Update on your application", "Unfortunately we are not moving forward"))
check("newsletter is not job mail", not em._looks_like_job_mail("Daily Briefing", "10 stories today"))

decoded = em._decode("=?x-bogus-charset?q?Hello?=")
check("bad charset header does not crash", isinstance(decoded, str) and "Hello" in decoded)

raw = ("From: a@b.com\nSubject: hi\nContent-Type: text/html; charset=x-bogus-charset\n\n"
       "<p>Interview invite <a href=\"https://example.com/t?id=1\">link</a></p>")
body = em._body(email.message_from_string(raw))
check("html-only body with bad charset is read", "Interview" in body)
check("links are removed from body", "https://" not in body)

m2 = email.message_from_string("From: a@b.com\nSubject: hi\n\nbody")
id1 = em._message_id(m2, "a@b.com", "hi")
check("missing Message-ID gets a stable id", id1.startswith("gen-") and id1 == em._message_id(m2, "a@b.com", "hi"))

check("503 busy error is transient", em._is_transient(RuntimeError("Gemini JSON call fail ho gayi: 503 UNAVAILABLE. high demand")))
check("json parse error is not transient", not em._is_transient(ValueError("Expecting value: line 1 column 1 (char 429)")))

sample = {"sender": "a", "subject": "b", "body": "c"}
orig_json = em.generate_json
try:
    em.generate_json = lambda *a, **k: [{"type": "interview", "company": "Acme"}]
    check("list answer from Gemini is handled", em.classify_email(sample).get("type") == "interview")
    em.generate_json = lambda *a, **k: "garbage"
    check("garbage answer becomes 'other'", em.classify_email(sample).get("type") == "other")
finally:
    em.generate_json = orig_json


def flow_tests():
    orig = (em.fetch_unread_emails, em.classify_email, em._find_application,
            em.notifications.notify, em.PROCESSED_FILE, em.FAILURES_FILE, em.time.sleep)
    try:
        em.time.sleep = lambda s: None
        em._find_application = lambda company: None
        notes = []
        em.notifications.notify = lambda *a, **k: notes.append(a)

        tmp = Path(tempfile.mkdtemp())
        em.PROCESSED_FILE = tmp / "processed.txt"
        em.FAILURES_FILE = tmp / "failures.json"
        counts = {"bad": 0, "ok": 0}
        mails = [
            {"message_id": "<bad@x>", "sender": "a@b.com", "subject": "Your application", "body": "x"},
            {"message_id": "<int@x>", "sender": "hr@acme.com", "subject": "Interview invite", "body": "x"},
        ]

        def fake1(mail):
            if mail["message_id"] == "<bad@x>":
                counts["bad"] += 1
                raise ValueError("Expecting value: line 1 column 1 (char 0)")
            counts["ok"] += 1
            return {"type": "interview", "company": "Acme", "job_title": "Dev", "summary": "Invite"}

        em.fetch_unread_emails = lambda *a, **k: list(mails)
        em.classify_email = fake1
        reports = [em.check_emails() for _ in range(4)]
        check("bad email is given up after 3 tries", counts["bad"] == em.MAX_FAILS)
        check("good interview mail processed exactly once", counts["ok"] == 1 and len(notes) == 1)
        check("report has the interview entry", len(reports[0]) == 1 and reports[0][0]["type"] == "interview")

        tmp2 = Path(tempfile.mkdtemp())
        em.PROCESSED_FILE = tmp2 / "processed.txt"
        em.FAILURES_FILE = tmp2 / "failures.json"
        seen = []
        mails2 = [{"message_id": "<t%d@x>" % i, "sender": "a@b.com", "subject": "Your application", "body": "x"} for i in (1, 2, 3)]

        def fake2(mail):
            seen.append(mail["message_id"])
            raise RuntimeError("Gemini JSON call fail ho gayi: 503 UNAVAILABLE. high demand")

        em.fetch_unread_emails = lambda *a, **k: list(mails2)
        em.classify_email = fake2
        em.check_emails()
        check("run stops after 2 busy errors in a row", seen == ["<t1@x>", "<t2@x>"])
        check("busy mails are not marked processed or counted", not (em._load_processed() - {""}) and em._load_failures() == {})
    finally:
        (em.fetch_unread_emails, em.classify_email, em._find_application,
         em.notifications.notify, em.PROCESSED_FILE, em.FAILURES_FILE, em.time.sleep) = orig


flow_tests()
print("\nResult:", "PASSED" if all(results) else "FAILED")
sys.exit(0 if all(results) else 1)
