import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
GENERATED_DIR = DATA_DIR / "generated"

# Folders ensure karo
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
GENERATED_DIR.mkdir(parents=True, exist_ok=True)

# Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# Database
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR / 'jobpilot.db'}")

# Matching and auto-apply
MATCH_THRESHOLD = int(os.getenv("MATCH_THRESHOLD", "80"))  # 80-90
AUTO_APPLY_ENABLED = os.getenv("AUTO_APPLY_ENABLED", "false").lower() == "true"
EMAIL_APPLY_ENABLED = os.getenv("EMAIL_APPLY_ENABLED", "false").lower() == "true"
REVIEW_BEFORE_SUBMIT = os.getenv("REVIEW_BEFORE_SUBMIT", "true").lower() == "true"
HUMAN_WAIT_MINUTES = int(os.getenv("HUMAN_WAIT_MINUTES", "10"))
AUTOPILOT_ENABLED = os.getenv("AUTOPILOT_ENABLED", "false").lower() == "true"
AUTOPILOT_MIN_SCORE = int(os.getenv("AUTOPILOT_MIN_SCORE", "85"))
AUTOPILOT_MAX_PER_DAY = int(os.getenv("AUTOPILOT_MAX_PER_DAY", "3"))
AUTOPILOT_ALLOW_AI_TEXT = os.getenv("AUTOPILOT_ALLOW_AI_TEXT", "false").lower() == "true"
MAX_APPLICATIONS_PER_DAY = int(os.getenv("MAX_APPLICATIONS_PER_DAY", "10"))

# Job search
DEFAULT_RESULTS_PER_SITE = int(os.getenv("DEFAULT_RESULTS_PER_SITE", "30"))
JOB_SITES = ["indeed"]


def validate_config():
    """Check karta hai ke zaroori settings maujood hain."""
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY .env file mein set nahi hai")
    return True