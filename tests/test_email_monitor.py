from app.services.email_monitor import fetch_unread_emails

# Pehle sirf connection test (Gemini aur database ko nahi chhuta)
mails = fetch_unread_emails(limit=5, since_days=7)
print("Unread emails mili:", len(mails))
for m in mails:
    print("-", m["sender"][:40], "|", m["subject"][:60])
