from app.services.github_discovery import discover_ai_repos, trending

print("=== Trending (pichhle 7 din ki nayi repos) ===")
for r in trending(days=7, limit=5):
    print(f"- {r['name']} | {r['stars']} stars | {r['language']} | bani: {r['created']}")

print("\n=== AI repos (pichhle 30 din mein active) ===")
for r in discover_ai_repos(days=30, per_topic=2):
    print(f"- {r['name']} | {r['stars']} stars | topic: {r['topic']}")
