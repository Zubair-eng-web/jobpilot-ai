from unittest.mock import patch

from playwright.sync_api import sync_playwright

from app.services.form_filler import fill_form

html = """<form>
<label for=a>First name *</label><input id=a required>
<label for=b>Last name</label><input id=b>
<label for=c>Email *</label><input id=c type=email required>
<label for=d>Mobile number *</label><input id=d required>
<label for=e>City</label><input id=e>
<label for=f>Expected salary *</label><input id=f type=number required>
<label for=g>Notice period</label><input id=g>
<label for=h>LinkedIn URL</label><input id=h>
<label for=i>Gender *</label>
<select id=i required><option value="">Select</option><option>Male</option><option>Female</option></select>
<label for=j>CNIC number *</label><input id=j required>
<label for=k>Willing to relocate? *</label>
<select id=k required><option value="">Select</option><option>Yes</option><option>No</option></select>
<label for=l>Why do you want this job? *</label><textarea id=l required></textarea>
<label><input type=checkbox required> I agree to the privacy policy *</label>
</form>"""

job = {
    "title": "Frontend Intern",
    "company": "Test Co",
    "description": "React, JavaScript",
}
profile = {
    "full_name": "Zubair Ali Lashari",
    "email": "candidate@example.com",
    "phone": "+920001234567",
    "city": "Hyderabad",
    "expected_salary": "PKR 70,000",
    "notice_period": "Immediate",
    "linkedin": "https://linkedin.com/in/candidate",
    "willing_to_relocate": "Yes",
    "gender": "",
}
resume = {"raw_text": "The candidate has experience building web applications."}

with (
    patch("app.services.form_filler.load_profile", return_value=profile),
    patch("app.services.form_filler.get_latest_resume", return_value=resume),
    patch(
        "app.services.form_filler.generate_text",
        return_value="I have experience building web applications.",
    ) as generate_text,
):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.set_content(html)
        result = fill_form(page, job)

        assert page.locator("#a").input_value() == "Zubair Ali"
        assert page.locator("#b").input_value() == "Lashari"
        assert page.locator("#c").input_value() == "candidate@example.com"
        assert page.locator("#d").input_value() == "+920001234567"
        assert page.locator("#e").input_value() == "Hyderabad"
        assert page.locator("#f").input_value() == "70000"
        assert page.locator("#g").input_value() == "Immediate"
        assert page.locator("#h").input_value() == "https://linkedin.com/in/candidate"
        assert page.locator("#i").input_value() == ""
        assert page.locator("#j").input_value() == ""
        assert page.locator("#k").input_value() == "Yes"
        assert page.locator("#l").input_value() == "I have experience building web applications."
        assert not page.locator('input[type="checkbox"]').is_checked()
        assert generate_text.call_count == 1
        assert result["unresolved"] == [
            "Gender",
            "CNIC number",
            "I agree to the privacy policy (checkbox/option)",
        ]
        assert ("Why do you want this job?", "ai") in result["filled"]
        print("Bhari:", result["filled"])
        print("Unresolved:", result["unresolved"])
        browser.close()
