import re
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app import config
from app.database import session_scope
from app.llm import generate_text
from app.models import Job
from app.services.job_matcher import get_latest_resume


def _slug(text):
    """File name ke liye safe text."""
    return re.sub(r"[^a-zA-Z0-9]+", "_", text or "").strip("_")[:40] or "job"


def generate_resume_text(resume, job):
    """Job ke keywords ke hisaab se resume tailor karta hai (kuch invent nahi karta)."""
    prompt = f"""
Rewrite this candidate's resume tailored for the job below.

STRICT RULES:
- Use ONLY facts present in the original resume. Never invent skills, jobs, degrees or numbers.
- Keep the original verbs and strength of claims. Do not upgrade "focused on" to "developed", or "learning" to "proficient".
- Keep ALL sections from the original, including LANGUAGES and the availability line (e.g. "Immediate / Internship, Remote / Hybrid / Onsite").
- Keep the header (name, email, phone, links) exactly as in the original.
- Always keep the full degree line with its dates, exactly as in the original (e.g. "Bachelor of Science in Artificial Intelligence (BS AI) | 01/2024 – Present").
- Reorder and reword to highlight what matches the job description.
- Use keywords from the job description only where the candidate truly has that skill.
- Plain text only. Section headings in CAPS: SUMMARY, SKILLS, EXPERIENCE, EDUCATION, PROJECTS.
- Use "- " for bullet points. No markdown symbols like ** or #.

ORIGINAL RESUME:
{resume["raw_text"][:10000]}

JOB TITLE: {job["title"]}
COMPANY: {job["company"]}
JOB DESCRIPTION:
{(job["description"] or "")[:5000]}
"""
    return generate_text(
        prompt,
        system_instruction="You are a professional resume writer who never fabricates information.",
        temperature=0.4,
    )


def generate_cover_letter_text(resume, job):
    """Job ke liye short, honest cover letter likhta hai."""
    prompt = f"""
Write a professional cover letter (150-220 words) for this job.

STRICT RULES:
- Use ONLY facts from the resume. Do not invent experience or skills.
- Mention the company name and job title naturally.
- Be honest: if the candidate is a student or fresher, say so confidently.
- Never use "extensive", "proficient", "well-versed", "expert" or "collaborative". Use "skilled in" or "experience building" instead.
- Mention only skills and activities that are written in the resume. Do not mention state management, teamwork, or collaboration unless the resume says so.
- Plain text, no markdown. Start with "Dear Hiring Manager,".
- End with "Sincerely," followed by the candidate's full name taken from the first line of the resume.

RESUME:
{resume["raw_text"][:8000]}

JOB TITLE: {job["title"]}
COMPANY: {job["company"]}
JOB DESCRIPTION:
{(job["description"] or "")[:4000]}
"""
    return generate_text(
        prompt,
        system_instruction="You write honest, concise cover letters.",
        temperature=0.6,
    )


def _save_pdf(text, file_path):
    """Plain text ko saaf PDF mein badalta hai."""
    styles = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=styles["Normal"], fontSize=10.5, leading=15)
    heading = ParagraphStyle(
        "heading", parent=styles["Heading3"], fontSize=12, spaceBefore=10, spaceAfter=4
    )

    doc = SimpleDocTemplate(
        str(file_path),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
    )

    story = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            story.append(Spacer(1, 6))
            continue
        safe = escape(line)
        is_heading = line.isupper() and len(line) < 40
        story.append(Paragraph(safe, heading if is_heading else body))

    doc.build(story)


def generate_documents(job_id):
    """Ek job ke liye resume + cover letter PDF banata hai. Paths return karta hai."""
    resume = get_latest_resume()

    with session_scope() as db:
        j = db.get(Job, job_id)
        if not j:
            raise ValueError(f"Job id {job_id} nahi mili")
        job = {
            "title": j.title,
            "company": j.company,
            "description": j.description,
        }

    base = f"{job_id}_{_slug(job['company'])}_{_slug(job['title'])}"
    resume_path = config.GENERATED_DIR / f"resume_{base}.pdf"
    cover_path = config.GENERATED_DIR / f"cover_{base}.pdf"

    _save_pdf(generate_resume_text(resume, job), resume_path)
    _save_pdf(generate_cover_letter_text(resume, job), cover_path)

    return {"resume_path": str(resume_path), "cover_letter_path": str(cover_path)}