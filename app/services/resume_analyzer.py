from pathlib import Path

import pdfplumber
from docx import Document

from app.database import session_scope
from app.llm import generate_json
from app.models import Resume


def extract_text(file_path):
    """PDF ya DOCX se plain text nikalta hai."""
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        with pdfplumber.open(path) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
        text = "\n".join(pages)
    elif suffix == ".docx":
        doc = Document(path)
        text = "\n".join(p.text for p in doc.paragraphs)
    else:
        raise ValueError("Sirf PDF ya DOCX supported hai")

    text = text.strip()
    if not text:
        raise ValueError("Resume se text nahi nikla (scanned PDF ho sakta hai)")
    return text


def analyze_resume(raw_text, target_role=""):
    """Gemini se skills, education, experience aur missing skills nikalta hai."""
    prompt = f"""
Analyze this resume and return JSON with exactly these keys:
- "name": string
- "skills": list of strings
- "education": list of objects {{"degree", "institution", "year"}}
- "experience": list of objects {{"title", "company", "duration", "summary"}}
- "total_experience_years": number
- "suggested_roles": list of 3-5 job titles that fit this person
- "missing_skills": list of important skills this person lacks for the target role
  (target role: "{target_role or 'best-fit role from suggested_roles'}")

Resume:
{raw_text[:12000]}
"""
    return generate_json(
        prompt,
        system_instruction="You are an expert resume analyst. Return only valid JSON.",
    )


def save_resume(file_path, raw_text, analysis, preferences=None):
    """Analysis ko database mein save karta hai aur resume id return karta hai."""
    with session_scope() as db:
        resume = Resume(
            file_path=str(file_path),
            raw_text=raw_text,
            skills=analysis.get("skills", []),
            education=analysis.get("education", []),
            experience=analysis.get("experience", []),
            missing_skills=analysis.get("missing_skills", []),
            preferences=preferences or {},
        )
        db.add(resume)
        db.flush()
        return resume.id


def process_resume(file_path, target_role="", preferences=None):
    """Poora flow: text nikalo -> analyze -> save. Agent isi ko call karega."""
    raw_text = extract_text(file_path)
    analysis = analyze_resume(raw_text, target_role)
    resume_id = save_resume(file_path, raw_text, analysis, preferences)
    analysis["resume_id"] = resume_id
    return analysis