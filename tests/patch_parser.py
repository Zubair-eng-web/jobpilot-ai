from pathlib import Path

p = Path("app/services/platforms.py")
t = p.read_text(encoding="utf-8")

if "subscriptions." in t:
    raise SystemExit("Patch pehle se laga hai.")

old1 = """    "twitter.com", "instagram.com", "youtube.com", "mailto:", "tel:",
)"""
new1 = """    "twitter.com", "instagram.com", "youtube.com", "mailto:", "tel:",
    "legal", "update", "cancel", "contact", "about", "cookie", "accessibility",
    "notification", "subscriptions.", "support.",
)"""

old2 = """    "click here", "unsubscribe", "edit alert", "manage alerts", "open", "read more",
}"""
new2 = """    "click here", "unsubscribe", "edit alert", "manage alerts", "open", "read more",
    "view in browser", "view email in browser", "view this email in your browser",
    "update preferences", "update your preferences", "email preferences",
    "privacy policy", "terms of service", "help center", "help centre", "contact us",
    "legal", "glassdoor", "indeed", "wellfound", "linkedin", "rozee", "rozee.pk",
    "mustakbil", "remotive",
}"""

old3 = """        if cfg["must"] and not any(m in low for m in cfg["must"]):"""
new3 = """        if urlsplit(href).path in ("", "/"):  # homepage link job nahi hota
            continue
        if cfg["must"] and not any(m in low for m in cfg["must"]):"""

for old in (old1, old2, old3):
    if old not in t:
        raise SystemExit("Purani line nahi mili, file badal chuki hai. Mujhe batao.")

Path("app/services/platforms.py.bak").write_text(t, encoding="utf-8")
p.write_text(t.replace(old1, new1).replace(old2, new2).replace(old3, new3), encoding="utf-8")
print("Parser patch lag gaya.")
