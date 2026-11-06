# JobPilot AI - Demo Script (about 8 minutes)

## Before the demo
1. venv active, .env ready, all flags false.
2. python -m tests.health_check (should pass).
3. streamlit run ui/chatbot.py and log in.

## Flow
| Min | Action | What to say |
|---|---|---|
| 0:00 | Introduce | Problem: job hunting is repetitive. JobPilot AI automates it safely. |
| 0:45 | Show architecture diagram | User, chatbot, agent, MCP tools, database. |
| 1:30 | Upload resume, "Analyze my resume" | Skills, education, experience, missing skills. |
| 2:30 | "Find AI jobs" | Discovery from legal sources, with scores. |
| 3:30 | "Show remote internships" | Advanced filters (remote, onsite, internship, international). |
| 4:15 | "Write a cover letter for job N" | Only real facts, no invented skills. |
| 5:00 | "Check expired jobs" | Dead links are marked Expired. |
| 5:30 | Apply on a job (dry run) | Dry run first, real submit needs confirmation. |
| 6:15 | Show human in the loop | CAPTCHA/OTP stops and emails the user. |
| 6:45 | "Follow up on stale applications" | Follow-up email draft, never auto-sent. |
| 7:15 | Tracker and daily report | Applied, Pending, Interview, Rejected, Selected. |
| 7:45 | Safety rules slide | Flags off by default, ToS respect, no bypass. |

## Backup plan
- If Gemini returns 429, wait 15 seconds (free tier limit).
- Keep screenshots of each step as a fallback.
