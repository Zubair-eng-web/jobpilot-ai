from unittest.mock import patch

from app import config
from app.services.career_apply import autopilot_ok

original_enabled = config.AUTOPILOT_ENABLED
original_min_score = config.AUTOPILOT_MIN_SCORE
original_allow_ai_text = config.AUTOPILOT_ALLOW_AI_TEXT
config.AUTOPILOT_ENABLED = True
config.AUTOPILOT_MIN_SCORE = 85
config.AUTOPILOT_ALLOW_AI_TEXT = False

good_job = {"score": 90, "description": "x" * 500}
ok_result = {"filled": [("Email", "profile")], "unresolved": []}
profile = {"email": "a@b.com", "phone": "+92300"}
resume = "Zubair Ali Lashari ... NexusBerry"

cases = {
    "sab theek": (good_job, ok_result, resume, profile),
    "score 80": ({**good_job, "score": 80}, ok_result, resume, profile),
    "chhoti description": (
        {**good_job, "description": "React"},
        ok_result,
        resume,
        profile,
    ),
    "unresolved field": (
        good_job,
        {"filled": [], "unresolved": ["Gender"]},
        resume,
        profile,
    ),
    "AI jawab": (
        good_job,
        {"filled": [("Why", "ai")], "unresolved": []},
        resume,
        profile,
    ),
    "TEMP resume": (good_job, ok_result, "[TEMP: add]", profile),
    "phone nahi": (
        good_job,
        ok_result,
        resume,
        {"email": "a@b.com", "phone": ""},
    ),
}

try:
    with patch("app.services.career_apply.autopilot_applied_today", return_value=0):
        for name, args in cases.items():
            result = autopilot_ok(*args)
            print(f"{name:20} -> {result}")
            assert result[0] is (name == "sab theek")

    config.AUTOPILOT_ENABLED = False
    with patch("app.services.career_apply.autopilot_applied_today", return_value=0):
        disabled = autopilot_ok(*cases["sab theek"])
    print(f"{'autopilot band':20} -> {disabled}")
    assert disabled == (False, "AUTOPILOT_ENABLED=false")
finally:
    config.AUTOPILOT_ENABLED = original_enabled
    config.AUTOPILOT_MIN_SCORE = original_min_score
    config.AUTOPILOT_ALLOW_AI_TEXT = original_allow_ai_text
