from pathlib import Path

from app.services.github_download import download_repo, list_downloaded

r = download_repo("octocat/Hello-World", force=True)
print(r)
print("Top-level:", sorted(p.name for p in Path(r["path"]).iterdir())[:10])
print("Downloaded repos:", list_downloaded())

try:
    download_repo("galat naam")
except ValueError as e:
    print("Galat naam rok diya:", e)
