from app.database import session_scope
from app.llm import generate_json
from app.models import Job
from app.services.job_matcher import get_latest_resume


def generate_interview_prep(job_id, num_questions=10):
    """Job aur resume ke hisaab se interview questions aur tips banata hai."""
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

    prompt = f"""
Prepare interview questions for this candidate and job. Return JSON with exactly these keys:
- "technical": list of objects {{"question", "answer_tip"}}
- "behavioral": list of objects {{"question", "answer_tip"}}
- "resume_gaps": list of objects {{"question", "answer_tip"}}
  (questions the interviewer will likely ask about skills the job needs but the resume lacks)
- "preparation_tips": list of 3-5 short strings

Return at least {num_questions} questions in total across technical, behavioral and resume_gaps. Use the exact dates and project names from the resume in answer_tip.
For every "answer_tip", use only facts explicitly present in the candidate skills,
experience, or education below. Do not assume the candidate used any library,
database, workflow, tool, or technology that is not listed. If a question concerns
something absent from the resume, advise the candidate to answer honestly that
they have not listed or described that experience; do not suggest claiming it.
Do not describe the candidate as proficient, experienced, or having used anything
unless the resume explicitly supports that claim.

Candidate skills: {resume["skills"]}
Candidate experience: {resume["experience"]}
Candidate education: {resume["education"]}

Job title: {job["title"]}
Company: {job["company"]}
Job description:
{(job["description"] or "No description")[:5000]}
"""
    return generate_json(
        prompt,
        system_instruction="You are an experienced interviewer and career coach. Return only valid JSON.",
        temperature=0.5,
    )