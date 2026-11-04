from playwright.sync_api import sync_playwright

from app.services.career_apply import fill_basic_fields, queue_job

print("Indeed job queue:", queue_job(13))  # error aana chahiye

profile = {
    "name": "Test User",
    "first_name": "Test",
    "last_name": "User",
    "email": "test@example.com",
    "phone": "+920000000000",
}
html = """<form>
<input name="first_name" required><input name="last_name">
<input type="email" name="email" required>
<input name="phone" placeholder="Mobile number">
<input name="linkedin" placeholder="LinkedIn URL" required>
</form>"""

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    try:
        page.set_content(html)
        print("Filled, missing:", fill_basic_fields(page, profile))
        page.wait_for_timeout(3000)
    finally:
        browser.close()
