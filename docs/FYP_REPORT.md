# JobPilot AI - Final Year Project Report

**Student name:** ____________________
**Roll number:** ____________________
**Supervisor:** ____________________
**Department / University:** ____________________
**Year:** 2026

## 1. Introduction
JobPilot AI is an AI career agent controlled from a chatbot. It reads a resume, finds jobs
from supported sources, scores them honestly, writes tailored resumes and cover letters using
only real facts, and tracks applications. Chat-based applications use user-reviewed previews;
optional automated submission is disabled by default.

## 2. Problem Statement
Job hunting is repetitive: reading many listings, rewriting CVs, filling similar forms, and
remembering to follow up. Fully automatic tools are risky because they can invent facts,
break platform rules, or submit applications without consent.

## 3. Objectives
1. Automate the repetitive steps of job hunting.
2. Keep the user in control of every irreversible action (human in the loop).
3. Never invent resume facts, skills or dates.
4. Respect the terms of service of job platforms and never bypass CAPTCHA or OTP.
5. Provide a simple chat interface backed by a standard tool protocol (MCP).

## 4. Technology Stack
| Area | Technology |
|---|---|
| Language | Python 3.11 |
| AI model | Google Gemini (with retries for free-tier limits) |
| Tool protocol | MCP (FastMCP), 43 tools |
| Chatbot UI | Streamlit with password login |
| Database | Neon Postgres (SQLite fallback), SQLAlchemy |
| Browser automation | Playwright (local PC only) |
| Documents | ReportLab (PDF) |
| Scheduling | APScheduler |
| Deployment | Docker, Render (chatbot only) |

## 5. System Modules
- Resume analyzer, job discovery, job matcher (0-100 score)
- Document generator (tailored resume and cover letter)
- Apply modules: email apply, career-page apply, optional autopilot (all off by default)
- Human in the loop: CAPTCHA, OTP, login and unknown questions stop the agent
- Tracker, email monitor, notifications, daily report
- Advanced filters, expired job detection, follow-up email drafts
- GitHub agent: discovery, summary, safe download, analysis, read-only bug scan, private repo creation, safe push

## 6. Architecture

## JobPilot AI - Architecture

```mermaid
flowchart TD
    U[User] --> UI[Streamlit Chatbot<br/>ui/chatbot.py]
    UI --> AG[Agent<br/>app/agent.py + Gemini]
    AG --> MCP[MCP Server<br/>43 tools]

    MCP --> RA[Resume Analyzer]
    MCP --> JD[Job Discovery<br/>Remotive / Lever / Greenhouse]
    MCP --> AL[Alert Email Reader<br/>IMAP]
    MCP --> JM[Job Matcher<br/>0-100 score]
    MCP --> DG[Document Generator<br/>Resume + Cover Letter PDF]
    MCP --> FU[Follow-up Generator]
    MCP --> EX[Expiry Checker]
    MCP --> FL[Advanced Filters]
    MCP --> GH[GitHub Agent<br/>read-only download, safe push]
    MCP --> TR[Tracker + Daily Report]

    DG --> HIL{Human in the Loop}
    HIL -->|approved| EA[Email Apply<br/>SMTP]
    HIL -->|approved| CA[Career Page Apply<br/>Local Worker + Playwright]
    HIL -->|CAPTCHA / OTP / unknown| NU[Notify User + Skip Job]

    RA --> DB[(Neon Postgres<br/>SQLite fallback)]
    JD --> DB
    AL --> DB
    JM --> DB
    TR --> DB

    SCH[Scheduler<br/>daily jobs] --> JD
    SCH --> AL
    SCH --> EX
    SCH --> TR
    CLIP[Chrome Button<br/>Clip Server] --> DB
```

### Layers
| Layer | Components | Purpose |
|---|---|---|
| Interface | Streamlit chatbot, Chrome button | User control |
| Intelligence | Gemini LLM wrapper with retries | Analysis, matching, writing |
| Tools | MCP server | Standard tool interface for the agent |
| Services | app/services/* | Business logic |
| Storage | Neon Postgres / SQLite | Jobs, applications, logs |
| Automation | Scheduler, local worker | Daily tasks, browser apply (PC only) |

### Deployment
- Cloud (Render): chatbot only.
- Local PC: worker (browser apply), clip server, scheduler.

## 7. Ethics, Safety and Responsible AI

## Ethics, Safety and Responsible AI

### 1. Human in the loop
Auto-apply, email apply, autopilot, and follow-up sending are OFF by default. In the
chat workflow, show a dry-run preview and obtain the user's explicit approval before
submitting or sending. If an automation flag is enabled, scheduled or queued work may
submit without a per-job confirmation; enable it only after deliberate configuration
and review of its limits.

### 2. Honesty of generated documents
The resume tailor and cover letter writer use only facts from the user's real resume.
They never invent skills, experience, dates or achievements. Exaggerating words
(for example "extensive", "proficient") are forbidden in prompts.

### 3. Respect for platform terms of service
LinkedIn, Indeed, Glassdoor, Rozee, Mustakbil, Wellfound and Remotive are used for
discovery only. The system never auto-applies there and never scrapes blocked sites.
Legal sources (public job boards, official APIs, user alert emails) are used instead.

### 4. No bypassing of security
CAPTCHA, OTP and bot detection are never bypassed. The agent stops, emails the user
and moves to the next job.

### 5. Privacy and data protection
- Secrets live only in .env and are never committed.
- Alert-email links contain account codes, so they are never sent to the LLM.
- The form filler never fills CNIC, passport, bank or password fields.
- Unknown form questions are never guessed; they become a task for the user.

### 6. Safe code handling (GitHub agent)
Downloaded repositories are read-only and never executed. Pushes scan for secrets first
and refuse public repositories.

### 7. Limitations and bias
- Match scores are an estimate, not a hiring decision.
- Alert emails contain only title and link, so relevance is approximate.
- LLM output can contain mistakes; the user must review every document.
- Free-tier rate limits can slow processing.

### 8. Accountability
All actions are logged in the database so the user can audit what the agent did.

## 8. Testing

## Test Results

Generated: 2026-11-07 04:59

Passed 13 of 13

| Test | Result | Seconds | Last line |
|---|---|---|---|
| tests.test_new_features | PASS | 11.4 | DB access OK |
| tests.test_github_create | PASS | 0.6 | name validation OK |
| tests.test_github_bugscan | PASS | 1.9 | repo validation OK (no network, no Gemini) |
| tests.test_agent_prompt | PASS | 2.8 | agent prompt OK (no Gemini call used) |
| tests.test_config | PASS | 0.2 | Validate: True |
| tests.test_models | PASS | 10.1 | Applications: 10 |
| tests.test_database | PASS | 6.5 | DB connected: 1 |
| tests.test_duplicate_detector | PASS | 13.7 | After filter: ['Data Analyst @ XYZ Corp'] |
| tests.test_tracker | PASS | 13.4 | - Python Developer / ABC Pvt Ltd / Applied |
| tests.test_human_in_loop | PASS | 17.3 | Result: {'status': 'Done', 'response': '123456'} |
| tests.test_autopilot | PASS | 3.6 | autopilot band       -> (False, 'AUTOPILOT_ENABLED=false') |
| tests.test_platforms | PASS | 0.6 | Rok diya: Domain sahi nahi: https://x.com (jaise r |
| tests.health_check | PASS | 31.2 | 1 cheezein FAIL hain. |

Excluded on purpose (real network or real apply): test_alert_reader (interactive, reads real emails), test_real_apply, test_email_apply,
test_career_apply, and tests that call Gemini heavily (free tier limit).

## 9. Demo Plan

## JobPilot AI - Demo Script (about 8 minutes)

### Before the demo
1. venv active, .env ready, all flags false.
2. python -m tests.health_check (should pass).
3. streamlit run ui/chatbot.py and log in.

### Flow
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

### Backup plan
- If Gemini returns 429, wait 15 seconds (free tier limit).
- Keep screenshots of each step as a fallback.

## 10. Conclusion and Future Work

## Conclusion and Future Work

### Conclusion
JobPilot AI shows that an AI agent can handle the repetitive parts of job hunting
(resume analysis, job discovery, scoring, tailored documents, tracking, follow-ups)
while the user keeps control of every irreversible action. The system uses an MCP server
with 43 tools, Gemini for language tasks, and Neon Postgres for storage.

Main results:
- Resume analysis and honest 0-100 job scoring.
- Discovery from legal sources only (public boards, official APIs, alert emails).
- Tailored resume and cover letters that never invent facts.
- Human in the loop: CAPTCHA, OTP, login and unknown questions stop the agent.
- Safe defaults: apply and send flags are off. Chat-based actions use dry-run previews; enabling autopilot can submit queued jobs without per-job confirmation.
- New in this phase: advanced filters, expired job detection, follow-up drafts,
  private GitHub repo creation, daily expiry scan and weekly follow-up reminder.

### Limitations
- Real company forms vary, so some applications end as "unconfirmed".
- Browser apply runs only on a local PC.
- Alert emails carry only a title and link, so relevance is approximate.
- Free Gemini tier allows about 15 requests per minute.
- Current testing used a temporary resume, so real submits stay disabled.

### Future Work
1. Verify email monitor classification on real recruiter emails.
2. Test career-page apply on real company forms with the real resume.
3. Tune parsers for LinkedIn, Rozee and Mustakbil alert emails.
4. Deeper bug detection (static analysis tools) on top of the current pattern scan.
5. Write-access workflows (PR creation) with a scoped token.
6. Interview practice mode with scored answers.
7. Multi-user support and role-based access.
8. Mobile-friendly notifications.

## 11. Screenshots

## Screenshots Checklist for the FYP Report

Take each screenshot with secrets hidden (.env, tokens, email passwords, alert links).

| # | Screen | Used in section |
|---|---|---|
| 1 | Chatbot login page | Implementation |
| 2 | Resume analysis result (skills, missing skills) | Resume module |
| 3 | Job list with scores | Matching |
| 4 | "Show remote internships" filter result | Advanced filters |
| 5 | Generated cover letter PDF | Documents |
| 6 | Dry-run apply result | Safety |
| 7 | Human-in-the-loop task (CAPTCHA/OTP) and notification email | Safety |
| 8 | Tracker with statuses | Tracking |
| 9 | Daily report email | Reports |
| 10 | "Check expired jobs" result | Expiry detection |
| 11 | Follow-up email draft | Follow-up |
| 12 | GitHub repo create preview (private) | GitHub agent |
| 13 | python -m tests.run_all_tests output | Testing |
| 14 | docs/ARCHITECTURE.md diagram rendered | Design |
| 15 | Neon database tables | Storage |

## 12. References
- Model Context Protocol: https://modelcontextprotocol.io
- Google Gemini API documentation
- Playwright, SQLAlchemy, Streamlit and APScheduler documentation
- Neon Postgres documentation
