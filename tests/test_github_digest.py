from app.services.github_digest import send_digest

d = send_digest(dry_run=True)
print("Nayi repos:", d["count"])
print(d.get("text", d.get("reason")))

if d["count"] and input("\nEmail asli mein bhejni hai? (yes/no): ").strip().lower() == "yes":
    print(send_digest())
    print("Dobara chalane par:", send_digest(dry_run=True).get("reason"))
else:
    print("Cancel.")
