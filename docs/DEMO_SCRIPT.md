# JobPilot AI - Demo Script (about 8 minutes)

## Before the demo
1. venv active, .env ready, all apply flags false.
2. `python -m tests.health_check` (should pass).
3. Build the UI once: `cd web`, `npm run build`, `cd ..`.
4. `uvicorn app.api.main:app --port 8000`, open http://127.0.0.1:8000 and log in.
5. Run `python -m tests.cleanup_example_jobs` so no fake test jobs show.

## Flow
| Min | Action | What to say |
|---|---|---|
| 0:00 | Introduce | Problem: job hunting is repetitive. JobPilot AI automates it safely. |
| 0:45 | Show architecture diagram | Web UI, FastAPI, agent, MCP tools, services, database. |
| 1:15 | Dashboard | Live numbers from the real database. |
| 1:45 | Resume Analyzer: upload and analyze | Skills, education, experience, missing skills. |
| 2:30 | AI Assistant: "Find AI jobs" | Legal sources only, scores attached. |
| 3:15 | Find Jobs: filters and Ctrl+K search | Remote, onsite, internship, international. |
| 3:45 | Job Matching and job detail panel | Strict, honest 0-100 scores. Estimates only. |
| 4:15 | Documents: generate for a job | Only real resume facts, no invented skills. |
| 5:00 | Approval Center: prepare an email apply | Nothing is sent. A one-time token and your approval are needed. |
| 5:45 | Show human in the loop | CAPTCHA or OTP stops the agent and emails the user. |
| 6:15 | Interviews and Follow-ups | Drafts only, sending goes through approvals. |
| 6:45 | Tracker, Notifications, Analytics | Applied, Pending, Interview, Rejected, Selected. |
| 7:15 | Automation Center and Audit log | Flags off, scheduler last runs, every action logged. |
| 7:45 | Safety rules | Flags off by default, ToS respect, no bypass. |

## Backup plan
- If Gemini returns 429, wait 15 seconds (free tier limit).
- Keep screenshots of each step as a fallback.
- Streamlit fallback: `streamlit run ui/chatbot.py`.
