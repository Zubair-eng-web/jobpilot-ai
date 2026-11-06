from app.agent import SYSTEM_PROMPT

for word in ["search_jobs_filtered", "check_expired_jobs", "list_stale_applications",
             "generate_followup_email", "create_github_repo", "PRIVATE", "kabhi send nahi"]:
    assert word in SYSTEM_PROMPT, "missing in prompt: " + word
assert "Urduor" not in SYSTEM_PROMPT
print("agent prompt OK (no Gemini call used)")
