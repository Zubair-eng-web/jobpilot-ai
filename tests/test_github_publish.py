from app.services.github_publish import preview

p = preview()
total_kb = sum(s for _, s in p["files"]) / 1024
print(f"Upload hongi: {len(p['files'])} files ({total_kb:.0f} KB)")
print("Chhodi gayi  :", p["excluded"]["files"], "files,", p["excluded"]["dirs"], "folders (.env, data, venv wagaira)")
print(".gitignore:", p["has_gitignore"], "| README:", p["has_readme"])

print("\nFiles:")
for rel, size in p["files"][:80]:
    print(f"  {rel} ({size} bytes)")
if len(p["files"]) > 80:
    print(f"  ... aur {len(p['files']) - 80} files")

print("\nSecrets mile:", len(p["secrets"]))
for s in p["secrets"][:20]:
    print("  -", s["type"], "|", s["file"], "| line", s["line"])
print("\nPush ke liye tayyar!" if not p["secrets"] else "\nRUKO: pehle upar ki lines theek karo.")
