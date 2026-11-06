from app.services.platforms import (
    add_platform, list_platforms, parse_alert_html, platform_for_sender, remove_platform,
)

html = """<table>
<tr><td><a href="https://www.linkedin.com/comm/jobs/view/123?trk=abc&utm_source=x">Junior AI Engineer</a><br>Acme · Karachi</td></tr>
<tr><td><a href="https://www.linkedin.com/jobs/search?keywords=ai">See all jobs</a></td></tr>
<tr><td><a href="https://www.linkedin.com/psettings/email/unsubscribe?x=1">Unsubscribe from alerts</a></td></tr>
<tr><td><a href="https://evil.example.com/jobs/1">Fake Job Title Here</a></td></tr>
<tr><td><a href="https://www.linkedin.com/comm/jobs/view/123?trk=zzz">Junior AI Engineer</a></td></tr>
<tr><td><a href="https://www.linkedin.com/comm/jobs/view/456">React Developer Intern</a></td></tr>
</table>"""

jobs = parse_alert_html(html, "linkedin")
print("Jobs mili:", len(jobs))
for j in jobs:
    print(" -", j["title"], "|", j["job_url"])

print(platform_for_sender("LinkedIn Job Alerts <jobalerts-noreply@linkedin.com>"))
print(platform_for_sender("Rozee <alerts@mail.rozee.pk>"))
print(platform_for_sender("Friend <x@gmail.com>"))

print(list(add_platform("testsite", ["testsite.com"]).keys()))
print("testsite" in list_platforms(), remove_platform("testsite"), "testsite" in list_platforms())
for bad in ("a", "Bad Name!"):
    try:
        add_platform(bad, ["x.com"])
    except ValueError as e:
        print("Rok diya:", str(e)[:40])
try:
    add_platform("okname", ["https://x.com"])
except ValueError as e:
    print("Rok diya:", str(e)[:40])
