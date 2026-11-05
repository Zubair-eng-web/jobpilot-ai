import asyncio
import builtins
import sys

# stdout MCP protocol ke liye hai, isliye saare print() stderr par
_orig_print = builtins.print
builtins.print = lambda *a, **k: _orig_print(*a, **{**k, "file": sys.stderr})

from mcp.server.fastmcp import FastMCP

from app.database import init_db, session_scope
from app.models import Job
from app.services import (
    auto_apply,
    career_apply,
    daily_report,
    discovery,
    email_apply,
    email_monitor,
    human_in_loop,
    interview_prep,
    job_matcher,
    job_search,
    notifications,
    resume_analyzer,
    tracker,
)
from app.services.document_generator import generate_documents

init_db()

mcp = FastMCP("JobPilot AI")


# ---------- Resume ----------
@mcp.tool()
async def analyze_resume(file_path: str, target_role: str = "") -> dict:
    """Resume (PDF/DOCX) se skills, education, experience aur missing skills nikalta hai aur save karta hai."""
    return await asyncio.to_thread(resume_analyzer.process_resume, file_path, target_role)


# ---------- Jobs ----------
@mcp.tool()
async def search_jobs(
    search_term: str,
    location: str = "",
    country: str = "Pakistan",
    results_per_site: int = 10,
    hours_old: int = 720,
) -> dict:
    """Indeed par jobs dhoondta hai aur nayi jobs save karta hai.
    search_term chhota rakho (jaise 'React Developer'), location alag do (jaise 'Karachi').
    search_term mein 'Remote', 'Pakistan' ya 'jobs' mat likho.
    Result mein 'found' (total mili) aur 'new' (nayi save hui) hote hain.
    hours_old: kitni purani jobs tak (720 = 30 din)."""
    return await asyncio.to_thread(
        job_search.search_and_save,
        search_term,
        location,
        results_per_site=results_per_site,
        country=country,
        hours_old=hours_old,
    )


@mcp.tool()
def add_job(
    title: str, company: str, job_url: str, description: str = "", location: str = ""
) -> dict:
    """Company career page ki job manually save karta hai. User se title, company, URL aur description lo."""
    return job_search.add_manual_job(title, company, job_url, description, location)


@mcp.tool()
async def discover_jobs(dry_run: bool = False) -> dict:
    """Greenhouse, Lever, Remotive (aur optional Google CSE) se legal sources par nayi jobs dhoondta hai.
    dry_run=True: sirf dikhata hai, save nahi karta."""
    return await asyncio.to_thread(discovery.discover_all, dry_run)


@mcp.tool()
async def match_jobs() -> list:
    """Saari unscored jobs ka resume ke saath match score (0-100) nikalta hai."""
    return await asyncio.to_thread(job_matcher.match_jobs)


@mcp.tool()
def list_top_jobs(min_score: float = 0, limit: int = 10) -> list:
    """Sabse zyada match score wali saved jobs dikhata hai."""
    with session_scope() as db:
        rows = (
            db.query(Job)
            .filter(Job.match_score >= min_score)
            .order_by(Job.match_score.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "job_id": j.id,
                "title": j.title,
                "company": j.company,
                "site": j.site,
                "score": j.match_score,
                "url": j.job_url,
            }
            for j in rows
        ]


# ---------- Documents ----------
@mcp.tool()
async def create_application_documents(job_id: int) -> dict:
    """Ek job ke liye customized resume aur cover letter PDF banata hai."""
    return await asyncio.to_thread(generate_documents, job_id)


# ---------- Auto apply ----------
@mcp.tool()
async def apply_job_by_email(job_id: int, to_email: str = "", dry_run: bool = True) -> dict:
    """
    Job par email se apply karta hai (tailored resume + cover letter attach).
    to_email khali ho to job description se HR email dhoondta hai.
    Hamesha pehle dry_run=True chalao aur user ko recipient, subject dikhao.
    dry_run=False sirf tab, jab user ne is conversation mein clearly haan kaha ho.
    """
    return await asyncio.to_thread(
        email_apply.apply_by_email, job_id, to_email or None, dry_run
    )


@mcp.tool()
def queue_career_apply(job_id: int) -> dict:
    """
    Company career page job ko local worker ki queue mein daalta hai.
    Browser PC par worker kholega, yahan nahi. Sirf user ki clear haan ke baad chalao.
    Indeed/LinkedIn jobs reject hoti hain.
    """
    return career_apply.queue_job(job_id)


@mcp.tool()
def requeue_needs_user_applications() -> dict:
    """NeedsUser applications ko dobara worker ki queue mein daalta hai. User ke jawab sikhane ke baad chalao."""
    return {"requeued": career_apply.requeue_needs_user()}


@mcp.tool()
async def run_auto_apply(
    dry_run: bool = True, min_score: float = -1, max_jobs: int = 0, job_id: int = 0
) -> dict:
    """
    Jobs par apply karta hai.
    job_id diya to sirf wahi job. Warna threshold se upar wali jobs.
    dry_run=True: sirf list dikhata hai. Asli apply sirf tab hoga jab
    dry_run=False ho AUR .env mein AUTO_APPLY_ENABLED=true ho.
    Asli apply se pehle user se confirmation zaroor lo.
    min_score: -1 ka matlab config ka MATCH_THRESHOLD.
    """
    return await asyncio.to_thread(
        auto_apply.run_auto_apply,
        dry_run,
        None if min_score < 0 else min_score,
        max_jobs or None,
        job_id or None,
    )


# ---------- Human in the loop ----------
@mcp.tool()
def get_pending_human_tasks() -> list:
    """Wo tasks jin par user ko kuch karna hai (CAPTCHA, OTP, login, sawal)."""
    return human_in_loop.get_pending_tasks()


@mcp.tool()
def resolve_human_task(task_id: int, response: str = "") -> bool:
    """User ne task kar diya. Task Done mark hota hai aur auto-apply aage chalta hai."""
    return human_in_loop.resolve_task(task_id, response)


@mcp.tool()
def cancel_human_task(task_id: int) -> bool:
    """User ne task skip kar diya."""
    return human_in_loop.cancel_task(task_id)


# ---------- Tracker ----------
@mcp.tool()
def list_applications(status: str = "") -> list:
    """Applications ki list. status: Queued/NeedsUser/Pending/Applied/Interview/Rejected/Selected (khali = sab)."""
    return tracker.list_applications(status or None)


@mcp.tool()
def get_summary() -> dict:
    """Har status ki applications ka count."""
    return tracker.get_summary()


@mcp.tool()
def update_application_status(application_id: int, status: str, notes: str = "") -> bool:
    """Application ka status badalta hai."""
    return tracker.update_status(application_id, status, notes)


# ---------- Interview, email, notifications, report ----------
@mcp.tool()
async def get_interview_prep(job_id: int, num_questions: int = 10) -> dict:
    """Job aur resume ke hisaab se interview questions aur tips."""
    return await asyncio.to_thread(interview_prep.generate_interview_prep, job_id, num_questions)


@mcp.tool()
async def check_emails(limit: int = 20, since_days: int = 7) -> list:
    """Inbox mein application confirmation, interview invite aur rejection dhoondta hai aur status update karta hai."""
    return await asyncio.to_thread(email_monitor.check_emails, limit, since_days)


@mcp.tool()
def get_notifications() -> list:
    """Unread notifications."""
    return notifications.get_unread()


@mcp.tool()
def mark_notifications_read() -> bool:
    """Saari notifications read mark karta hai."""
    return notifications.mark_all_read()


@mcp.tool()
async def get_daily_report(hours: int = 24, send_email: bool = False) -> str:
    """Pichhle `hours` ghanton ki report: nayi jobs, top matches, status, pending tasks."""
    return await asyncio.to_thread(daily_report.generate_daily_report, hours, send_email)


# ---------- GitHub ----------
@mcp.tool()
async def github_trending_ai(days: int = 7) -> list:
    """Pichhle `days` mein bani nayi AI repos (agentic AI, MCP, LLM, automation), stars ke hisaab se.
    Ye GitHub ka official trending nahi, andaza hai."""
    from app.services import github_digest
    return await asyncio.to_thread(github_digest.trending_ai, days)


@mcp.tool()
async def github_discover_ai(days: int = 30) -> list:
    """AI topics ki mashhoor repos jo pichhle `days` mein active rahi hain."""
    from app.services import github_discovery
    return await asyncio.to_thread(github_discovery.discover_ai_repos, days)


@mcp.tool()
async def github_repo_summary(repo: str) -> dict:
    """Repo ka summary: purpose, technologies, features, stars, license. repo 'owner/repo' shakal mein."""
    from app.services import github_summary
    return await asyncio.to_thread(github_summary.summarize_repo, repo)


@mcp.tool()
async def github_download_repo(repo: str, force: bool = False) -> dict:
    """Public repo ko data/repos mein download karta hai. Code kabhi run nahi hota, sirf files padhne ke liye."""
    from app.services import github_download
    return await asyncio.to_thread(github_download.download_repo, repo, force)


@mcp.tool()
async def github_analyze_repo(repo: str, use_ai: bool = True) -> dict:
    """Repo analyze karta hai: structure, languages, tests/CI/license, secret scan, aur AI notes.
    Zaroorat par khud download karta hai. Code kabhi run nahi hota."""
    from app.services import github_analysis
    result = await asyncio.to_thread(github_analysis.analyze_repo, repo, use_ai)
    result.pop("tree", None)
    return result


@mcp.tool()
def github_list_downloaded() -> list:
    """Wo repos jo data/repos mein download ho chuki hain."""
    from app.services import github_download
    return github_download.list_downloaded()


@mcp.tool()
async def github_send_digest(dry_run: bool = True) -> dict:
    """Nayi AI repos ka digest. Hamesha pehle dry_run=True chalao aur user ko dikhao.
    dry_run=False (email bhejna) sirf tab jab user is conversation mein clearly haan kahe."""
    from app.services import github_digest
    return await asyncio.to_thread(github_digest.send_digest, dry_run)


if __name__ == "__main__":
    mcp.run()  # stdio transport