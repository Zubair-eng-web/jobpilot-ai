from app.services.github_create import create_private_repo

r = create_private_repo("jobpilot-test-repo", "demo", confirm=False)
assert r["ok"] and r["created"] is False and r["preview"]["private"] is True
print("preview OK (no network call made)")

bad = create_private_repo("bad name!", "", confirm=False)
assert bad["ok"] is False
print("name validation OK")
