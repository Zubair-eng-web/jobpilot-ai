from app.services.email_apply import apply_by_email, find_contact_emails

# 1. Email nikalna
text = "Send CV to hr@abccompany.pk or careers@abccompany.pk. Ignore noreply@abc.com"
print("Found:", find_contact_emails(text))

# 2. Dry run (job 14, test email ke saath)
print(apply_by_email(14, to_email="hr@abccompany.pk", dry_run=True))

# 3. Safety: dry-run mode sends no email
print(apply_by_email(14, to_email="hr@abccompany.pk", dry_run=True))
