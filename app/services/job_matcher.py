import time

from app import config
from app.database import session_scope
from app.llm import generate_json
from app.models import Job, Resume


def get_latest_resume():
    """Sabse naya resume dict ki shakal mein return karta hai."""
    with session_scope() as db:
        r = db.query(Resume).order_by(Resume.id.desc()).first()
        if not r:
            raise ValueError("Pehle resume upload/analyze karo")
        return {
            "id": r.id,
            "raw_text": r.raw_text,
            "skills": r.skills,
            "experience": r.experience,
            "education": r.education,
        }


def match_job(resume, job):
    """Resume aur ek job ka match score nikalta hai (0-100)."""
    prompt = f"""
Compare this candidate with the job and return JSON with exactly these keys:
- "match_score": number 0-100 (be strict and realistic)
- "matched_skills": list of strings
- "missing_skills": list of strings
- "experience_fit": "low" | "medium" | "high"
- "reason": one short sentence

Candidate skills: {resume["skills"]}
Candidate experience: {resume["experience"]}
Candidate education: {resume["education"]}

Job title: {job["title"]}
Company: {job["company"]}
Job description:
{(job["description"] or "No description")[:6000]}
"""
    result = generate_json(
        prompt,
        system_instruction="You are a strict recruiter. Return only valid JSON.",
    )
    score = float(result.get("match_score", 0))
    result["match_score"] = max(0.0, min(100.0, score))
    return result


def match_jobs(only_unscored=True, delay=1.5):
    """Saari jobs score karta hai, database update karta hai, sorted list return karta hai."""
    resume = get_latest_resume()

    with session_scope() as db:
        query = db.query(Job)
        if only_unscored:
            query = query.filter(Job.match_score == 0)
        jobs = [
            {
                "id": j.id,
                "title": j.title,
                "company": j.company,
                "description": j.description,
                "job_url": j.job_url,
            }
            for j in query.all()
        ]

    results = []
    for job in jobs:
        try:
            detail = match_job(resume, job)
        except Exception as e:
            print(f"[matcher] {job['title']} skip: {e}")
            continue

        with session_scope() as db:
            row = db.get(Job, job["id"])
            row.match_score = detail["match_score"]
            row.match_details = detail

        results.append(
            {
                "job_id": job["id"],
                "title": job["title"],
                "company": job["company"],
                "score": detail["match_score"],
                "qualifies": detail["match_score"] >= config.MATCH_THRESHOLD,
                "reason": detail.get("reason", ""),
            }
        )
        time.sleep(delay)  # free tier rate limit se bachne ke liye

    return sorted(results, key=lambda x: x["score"], reverse=True)