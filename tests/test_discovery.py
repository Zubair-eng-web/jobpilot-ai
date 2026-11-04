from app.services.discovery import _clean_html, _loc_ok, _title_ok, discover_all, load_sources

src = load_sources()
print("Filter test:")
print(" Frontend Intern        ->", _title_ok("Frontend Intern", src))
print(" Senior React Developer ->", _title_ok("Senior React Developer", src))
print(" Internal Tools Manager ->", _title_ok("Internal Tools Manager", src))
print(" Remote (EU)            ->", _loc_ok("Remote (EU)", src))
print(" New York               ->", _loc_ok("New York", src))
print(" HTML                   ->", _clean_html("&lt;p&gt;React &amp; Node&lt;/p&gt;"))

print("\nLive (save nahi karta):")
print(discover_all(dry_run=True))
