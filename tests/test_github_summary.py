import json

from app.services.github_summary import summarize_repo

r = summarize_repo("n8n-io/n8n")
print(json.dumps(r, indent=2, ensure_ascii=False))
