from app.services import alert_reader as ar

star = "\u2605"
gd = f"""<table>
<tr><td><a href="https://www.glassdoor.com/partner/jobListing.htm?jobListingId=1&guid=a">Reply 3.8 {star} Junior React Developer London, England</a></td></tr>
<tr><td><a href="https://www.glassdoor.com/partner/jobListing.htm?jobListingId=2&guid=a">Datamatics 3.3 {star} Senior Data Engineer Rawalpindi</a></td></tr>
<tr><td><a href="https://www.glassdoor.com/partner/jobListing.htm?jobListingId=3&guid=a">Eurus Technologies Frontend Intern Rawalpindi</a></td></tr>
<tr><td><a href="https://www.glassdoor.com/Job/x-jobs-SRCH_IL.0,5.htm">See more jobs</a></td></tr>
</table>"""
gd2 = f"""<tr><td><a href="https://www.glassdoor.com/partner/jobListing.htm?jobListingId=1&guid=ZZZ">Reply 3.8 {star} Junior React Developer London, England</a></td></tr>"""
ind = """
<a href="https://pk.indeed.com/rc/clk/dl?jk=1">Nursing Superintendent</a>
<a href="https://pk.indeed.com/rc/clk/dl?jk=2">Junior Web Developer</a>
<a href="https://pk.indeed.com/jobs?q=x&fromage=1">since yesterday</a>
"""
wf = """<a href="https://links.wellfound.com/s/c/uLPrDabc">Learn More</a>"""
emails = [
    {"platform": "glassdoor", "subject": "x", "html": gd},
    {"platform": "glassdoor", "subject": "y", "html": gd2},
    {"platform": "indeed", "subject": "z", "html": ind},
    {"platform": "wellfound", "subject": "New jobs: Applied AI Engineer at transcurators and 0 more jobs", "html": wf},
    {"platform": "wellfound", "subject": "Make the most of your job search.", "html": wf},
]

orig = ar._existing_keys
ar._existing_keys = lambda: (set(), {("indeed", "junior web developer")})
r = ar.process_emails(emails, dry_run=True, use_ai=False)
print("=== Offline test (nakli emails) ===")
print("Nayi jobs:", r["new"], "(expected 1: Frontend Intern. London wali job location filter se hat jati hai)")
assert r["new"] == 1, "offline alert test: expected 1 new job"
print("Wellfound subject:", r["subject_only"])
ar._existing_keys = orig

print("\n=== Asli emails (dry run: kuch save ya email nahi hota) ===")
res = ar.run_alert_reader(since_days=7, dry_run=True)
for plat, s in res["stats"].items():
    print(plat, s)
print("\nNayi relevant jobs:", res["new"])
print(res["text"] or "Koi nayi relevant job nahi.")

if (res["new"] or res["subject_only"]) and input(
    "\nSave karke email bhejni hai? (yes/no): "
).strip().lower() == "yes":
    r2 = ar.run_alert_reader(since_days=7, dry_run=False)
    print("Saved:", r2["saved"], "| Email:", r2["notified"])
    print("Dobara chalane par nayi jobs:", ar.run_alert_reader(since_days=7, dry_run=True, use_ai=False)["new"], "(0 hona chahiye)")
else:
    print("Cancel.")
