import json

from app import config

PROFILE_PATH = config.DATA_DIR / "profile.json"

TEMPLATE = {
    "full_name": "Zubair Ali",
    "email": "",
    "phone": "",
    "city": "",
    "country": "Pakistan",
    "address": "",
    "linkedin": "",
    "github": "",
    "portfolio": "",
    "current_status": "Student (BS AI, University of Sindh)",
    "years_experience": "",
    "available_from": "",
    "notice_period": "",
    "expected_salary": "",
    "work_authorization": "",
    "willing_to_relocate": "",
    "remote_ok": "",
    "languages": "Urdu (Native), English (Intermediate)",
    "gender": "",
    "date_of_birth": "",
    "disability_status": "",
    "other_notes": "",
}


def create_template():
    if PROFILE_PATH.exists():
        return False
    PROFILE_PATH.write_text(
        json.dumps(TEMPLATE, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return True


def load_profile():
    if not PROFILE_PATH.exists():
        create_template()
    return json.loads(PROFILE_PATH.read_text(encoding="utf-8"))


def missing_fields():
    """Khali fields. Inka jawab agent kabhi guess nahi karega."""
    return [key for key, value in load_profile().items() if not str(value).strip()]
