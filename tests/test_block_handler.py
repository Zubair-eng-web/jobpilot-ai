from contextlib import contextmanager
from unittest.mock import patch

from playwright.sync_api import sync_playwright
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.models import HumanTask
from app.services import human_in_loop
from app.services.career_apply import handle_block

job = {"title": "Frontend Intern", "company": "Test Co"}
pages = {
    "normal form + reCAPTCHA footer": (
        "<form><input name=x></form><p>Protected by reCAPTCHA</p>"
    ),
    "captcha": "<p>Please verify you are human</p>",
    "login": "<input type=password>",
}

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
HumanTask.__table__.create(bind=engine)
test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@contextmanager
def test_session_scope():
    session = test_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


with (
    patch.object(human_in_loop, "session_scope", test_session_scope),
    patch("app.services.notifications.notify") as notify,
):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        results = {}
        for name, html in pages.items():
            page.set_content(html)
            results[name] = handle_block(page, None, job, wait_s=5)
            print(f"{name} -> {results[name]}")
        browser.close()

    pending_count = len(human_in_loop.get_pending_tasks())
    print("Pending tasks baqi:", pending_count)

    assert results == {
        "normal form + reCAPTCHA footer": "clear",
        "captcha": "timeout",
        "login": "timeout",
    }
    assert pending_count == 0
    assert notify.call_count == 2
    assert [call.args[1] for call in notify.call_args_list] == [
        "Action chahiye: captcha",
        "Action chahiye: question",
    ]

engine.dispose()
