import json
import sys

from app.services.profile import PROFILE_PATH, load_profile

if len(sys.argv) != 3:
    raise SystemExit('Usage: python -m tests.add_answer "question" "answer"')

question, answer = sys.argv[1], sys.argv[2]
profile = load_profile()
profile.setdefault("custom_answers", {})[question] = answer
PROFILE_PATH.write_text(
    json.dumps(profile, indent=2, ensure_ascii=False),
    encoding="utf-8",
)
print("Saved:", question, "->", answer)
