import json

from app.services.github_analysis import analyze_repo

name = input("Repo (owner/repo) [Enter = modelcontextprotocol/python-sdk]: ").strip()
r = analyze_repo(name or "modelcontextprotocol/python-sdk")

print("\n=== Static scan (code chalaya nahi gaya) ===")
print("Files:", r["files"], "| Languages:", r["languages"])
print("Config files:", r["config_files"])
print("Tests:", r["has_tests"], "| CI:", r["has_ci"], "| License:", r["has_license"], "| Docker:", r["has_docker"])
print("Install hooks:", r["install_hooks"])
print("Risk hints:", r["risk_hints"])
print("Secrets mile:", r["secrets_total"])
for s in r["secrets_found"][:5]:
    print("  -", s["type"], "|", s["file"], "| line", s["line"])

print("\n=== AI analysis ===")
for k in ("architecture", "ai_technologies", "strengths", "code_quality_notes",
          "possible_issues", "verdict"):
    if k in r:
        print(f"{k}:", json.dumps(r[k], ensure_ascii=False, indent=2))
if "ai_error" in r:
    print("AI error:", r["ai_error"])
