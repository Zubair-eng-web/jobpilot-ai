# JobPilot AI

JobPilot AI is a chatbot-based career assistant built with an MCP server (43 tools) and Gemini. It analyzes a resume, discovers and scores jobs, writes tailored resumes and cover letters, tracks applications, and applies only with your approval. You control everything from the web UI (Next.js + FastAPI) or the Streamlit chatbot (fallback).

Last updated: 2026-11-21

## Project status

The backend is implemented and tested locally: 14 of 14 curated test processes exited successfully (see docs/TEST_RESULTS.md), 43 MCP tools, 7 scheduler jobs. Note: the runner counts exit codes only, and the health-check output may still show a failed item. The health check was fixed in step 19 (all OK); re-run `python -m tests.health_check` to confirm.

### Implemented

- Streamlit chatbot (hacker-style UI) with password login, read-only quick actions and live safety status chips.
- Resume analysis (skills, education, experience, missing skills) and a profile answer bank (data/profile.json).
- Job discovery: Indeed (python-jobspy), Remotive, Lever, Greenhouse, platform alert emails (Glassdoor, Indeed, Wellfound, Remotive; LinkedIn, Rozee, Mustakbil ready) and a Chrome "send to JobPilot" button.
- Matching (0-100, strict and honest), advanced filters (remote, onsite, internship, international), duplicate detection, expired job detection (stored in the database).
- Tailored resume and cover letter PDFs using only real resume facts.
- Apply: email apply, career-page apply on your PC (you review before submit), optional autopilot. All off by default.
- Human in the loop: CAPTCHA, OTP, login or unknown question stops the agent, emails you, and moves to the next job.
- Tracking (Applied, Pending, Interview, Rejected, Selected), email monitor, notifications, daily report, interview prep.
- Follow-up flow: followups_due, draft_followup_email, send_followup_email (dry run by default), mark_followup_done.
- GitHub agent: trending and AI repos, summaries, safe download, analysis, read-only bug scan, private repo list and download, private repo creation, daily digest, safe private push.
- Online API key panel: paste a new key in the chatbot, it is tested (Gemini), encrypted and saved in the database.
- Neon Postgres support (SQLite fallback), Dockerfile, scheduler.

### Not yet verified on real data

- Email monitor classification on real recruiter emails.
- Career-page apply on a real company form (only fake forms tested).
- Autopilot real submit (only its safety rules are tested).
- Render live deployment and the online key panel there.
- LinkedIn, Rozee and Mustakbil alert emails (parsers untuned).

### Still to do (planned for later)

- Real resume and profile.json (autopilot refuses to run while the [TEMP] line is in the resume).
- Verify email monitor, career-page apply and autopilot on real data; tune alert parsers.
- Final personal data scan and private GitHub push (python -m tests.personal_scan, then python -m tests.test_github_push).

### Decided not to do

- Render / Docker deployment (the Dockerfile exists but is not built or deployed).
- Screenshots and the FYP Word report.

## How it works

1. You send a request in the Streamlit chatbot.
2. The agent (Gemini) picks MCP tools from app/mcp_server.py.
3. Tools call services in app/services/ (resume, jobs, documents, tracking, email, browser, GitHub).
4. Data is stored in SQLite by default, or Postgres when DATABASE_URL is set.
5. Real submissions need a dry run first and your clear confirmation.

## Main components

| Component | Purpose |
|---|---|
| ui/ | Chatbot, hacker theme (theme.py), API key panel (key_panel.py) |
| app/agent.py | Chat agent and MCP orchestration |
| app/mcp_server.py | MCP server and 43 tool definitions |
| app/services/ | Resume, discovery, matching, documents, tracking, email, browser, GitHub logic |
| app/services/secrets_store.py | Encrypted key storage in the database |
| app/database.py, app/models.py | Database connection and models |
| app/scheduler.py | Daily jobs |
| app/worker.py | Local browser apply worker (PC only) |
| app/clip_server.py | Local endpoint for the Chrome button |
| docs/ | Architecture, ethics, demo script, test results, conclusion, FYP report |

## Requirements

- Python 3.11 and PowerShell.
- Gemini API key (GEMINI_API_KEY).
- Optional credentials for email, GitHub and Postgres.
- Playwright Chromium for browser automation.
- For any online deployment: APP_PASSWORD, SECRETS_KEY and a persistent Postgres DATABASE_URL.

## Local setup

```powershell
cd E:\MCP_SERVER_AGENT\jobpilot-ai
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
```

If activation is blocked: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate again. Create the venv only once; if it already exists, just activate it.

Create `.env` in the project root (there is no .env.example):

```dotenv
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=use_a_model_available_to_your_key
```

| Setting | Used for | Notes |
|---|---|---|
| APP_PASSWORD | Chatbot login and enabling the key panel | If unset, login is disabled. Set it before any online use. |
| SECRETS_KEY | Encrypting keys saved in the panel | Long random text. Keep it stable; changing it makes saved keys unreadable. If unset, encryption falls back to a weak default, so always set it. |
| CANDIDATE_NAME | Name on drafts when profile.json is missing | Needed on hosts like Render. |
| DATABASE_URL | Database | Default is local SQLite (data/jobpilot.db). Use a Postgres/Neon URL for hosting. |
| SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, NOTIFY_EMAIL_TO | Notifications and email apply | Optional. |
| IMAP_HOST, IMAP_USER, IMAP_PASSWORD | Inbox monitor and alert emails | Optional. |
| GITHUB_TOKEN | GitHub read and private repo operations | Optional. Keep its permissions small. |
| GITHUB_WRITE_TOKEN, GITHUB_REPO | GitHub push | Optional, only if used by the push workflow. |
| GOOGLE_CSE_KEY, GOOGLE_CSE_CX | Google Custom Search discovery | Optional. |
| CLIP_TOKEN, CLIP_PORT | Chrome button server | Optional. |
| AUTO_APPLY_ENABLED, EMAIL_APPLY_ENABLED, AUTOPILOT_ENABLED, FOLLOWUP_SEND_ENABLED | Submission and sending switches | Keep all false unless deliberately enabled. |
| MATCH_THRESHOLD, MAX_APPLICATIONS_PER_DAY, AUTOPILOT_MIN_SCORE, AUTOPILOT_MAX_PER_DAY, AUTOPILOT_ALLOW_AI_TEXT, REVIEW_BEFORE_SUBMIT, HUMAN_WAIT_MINUTES, DEFAULT_RESULTS_PER_SITE, MAX_NEW_PER_RUN | Matching and automation limits | Optional tuning. |
| SEARCH_TERM, SEARCH_LOCATION, SEARCH_COUNTRY | Scheduler job search | Optional. |
| SEARCH_HOUR, ALERT_HOUR, EXPIRY_HOUR, FOLLOWUP_HOUR, GITHUB_DIGEST_HOUR, REPORT_HOUR | Scheduler times | Optional, machine local time. |

Local-only data (not on GitHub): data/profile.json, data/sources.json, data/platforms.json, uploads, generated files, database. Never commit them.

## Run

```powershell
streamlit run ui/chatbot.py      # chatbot (http://localhost:8501)
python -m app.scheduler          # daily jobs
python -m app.worker             # career-page apply (PC only, browser visible)
python -m app.clip_server        # Chrome button server
python -m tests.health_check     # quick check
python -m tests.run_all_tests    # curated safe tests, rewrites docs/TEST_RESULTS.md
```

First session: upload a text-based PDF or DOCX in the sidebar, analyze it, then ask for jobs. Keep data/profile.json accurate; the form filler never guesses.

Chrome button: set CLIP_TOKEN, run the clip server, run `python -m tests.make_button`, open data/jobpilot_button.html and drag the link to the bookmarks bar. Keep that file private.

Helper scripts: tests/personal_scan.py (personal data in pushable files), tests/publish_preview.py (push preview), tests/cleanup_example_jobs.py (remove fake test jobs before screenshots or demos).

## Run the new web UI (recommended)

```powershell
# one-time (and after every UI change): build the static export, needs Node 20+
cd web
npm install
npm run build
cd ..
# serve API + UI together
uvicorn app.api.main:app --port 8000
```

Open http://127.0.0.1:8000 (manual run) or http://127.0.0.1:8010 (auto-start). For UI development run `npm run dev` in web/ (port 3000) next to uvicorn; it proxies /api to port 8000. The Streamlit chatbot (`streamlit run ui/chatbot.py`) stays as a fallback.

## Check scripts

| Command | Purpose |
|---|---|
| `python -m tests.verify_state` | Read-only overall check: .env, safety flags, profile.json, .gitignore, health check, preflight |
| `python -m tests.check_step20` | Lists empty profile fields and resume files containing [TEMP] (no personal values printed) |
| `python -m tests.check_step24` | Checks the Startup shortcut, port 8010 and recent log errors |

## Scheduler

Default local times (change with env vars): expiry scan 06:30, job search 07:00, alert emails 07:30, daily report 08:00, GitHub digest 09:00, follow-up reminder every Monday 10:00, inbox check every 30 minutes.

## Online API key panel

Managed keys: GEMINI_API_KEY, GITHUB_TOKEN, SMTP_PASSWORD, IMAP_PASSWORD. Gemini keys are tested before saving. Keys are encrypted and stored in the database, never shown in full, and take priority over .env. "Remove saved key" falls back to .env. The panel is shown only after login when APP_PASSWORD is set.

## Deployment

The multi-stage Dockerfile builds the Next.js static export (web/out) and serves it together with the FastAPI API (uvicorn, port from $PORT, default 8000). Streamlit is not started; it remains a local fallback. Set environment variables in the host, never in the image. For hosting set APP_PASSWORD, SECRETS_KEY, CANDIDATE_NAME and a Postgres DATABASE_URL. The container disk is temporary. The worker and clip server are local PC components. A live Render deployment is not confirmed. Deployment was skipped by decision.

## Safety rules

- Auto-apply, email apply, autopilot and follow-up sending are off by default. Every apply starts with a dry run and real submits need clear confirmation.
- No auto-apply on Indeed, LinkedIn, Glassdoor, Rozee, Mustakbil, Wellfound or Remotive (terms of service). They are discovery only; you apply yourself.
- CAPTCHA and bot detection are never bypassed. The agent stops and asks you.
- The form filler never guesses. Unknown answers become a task for you. It never fills CNIC, passport, bank or password fields.
- Resume tailoring and cover letters use only facts from your real resume. They never invent skills, experience or dates.
- Downloaded GitHub code is read only and never run. Pushes scan for secrets first and refuse public repos. Repos are created private only.
- Alert-email links carry account codes, so they are never sent to the model.
- Autopilot refuses to run while the [TEMP] placeholder is in the resume. Testing uses a temporary resume, so keep all apply flags off until a real resume is added.
- Do not rely on the model alone as a security boundary. Review every generated document.

## Limits

- Free Gemini tier allows about 15 requests per minute (calls are spaced and retried).
- Browser apply runs on a PC, not in the cloud.
- Every company form is different, so some applications end as "unconfirmed" and need you.
- Alert emails give only a title and a link, so relevance is a rough guess. Open the real page and use the Chrome button for a real score.
- Scores are estimates, not hiring decisions.

## Problems we hit and how we solved them

| Problem | Fix |
|---|---|
| Gemini model 404 | Updated GEMINI_MODEL in .env |
| Gemini 503 and 429 | Retries with waits, spaced calls on the free tier |
| LinkedIn and Google blocked scraping | Dropped scraping; use legal sources and alert emails |
| Fake placeholder URL saved as a job | URL validation and cleanup scripts |
| Agent repeated old answers | Rule to always fetch fresh data, "new chat" button |
| min_score=0 was ignored | MCP tool default fixed (-1 means use threshold) |
| Tool schema error on an argument called title | Schema cleaner fixed |
| A test ran a real apply when the flag was on | Tests use dry runs; health check verifies flags are off |
| Cover letters exaggerated skills | Stricter prompts and real name at the end |
| Google Custom Search API returned 403 | Fallback: add company links manually |
| Alert emails: junk links, repeats, US/UK jobs | Text filters, job-ID dedupe, location filter |
| Wrong Postgres driver | Installed psycopg[binary] |
| Duplicate follow-up tools | Kept one flow (followups_due, draft_followup_email, send_followup_email, mark_followup_done) |
| Expired job IDs lost on Render redeploy | Stored in the expired_jobs database table |
| Test rows (example.com) piling up in the database | tests/cleanup_example_jobs.py, unique URLs in test_models |
| Real name inside test files before pushing | personal_scan and generic test data |
| Push check refused 1282 files (web/.next and web/out counted) | Exclude list of the push script must skip web/.next, web/out, web/node_modules (fix pending) |

## Steps log

1. Environment, libraries, folder structure
2. Config and Gemini wrapper (with retries)
3. Database and models (later moved to Neon Postgres)
4. Resume analyzer, job search, job matcher
5. Duplicate detector, document generator
6. Tracker, human in the loop, auto-apply with safety rules
7. Interview prep, notifications (SMTP), email monitor (IMAP), daily report
8. MCP server, agent, scheduler, Streamlit chatbot
9. Email apply, local worker, form filler, autopilot rules
10. Profile answer bank, manual job add, discovery (Remotive, Lever, Greenhouse), Chrome button
11. Password login, Neon Postgres, Dockerfile, private GitHub repo
12. GitHub agent (discovery, summary, download, analysis, digest, safe push)
13. Alert-email reader and platform registry
14. Advanced filters, expired job detection, follow-up flow, scheduler jobs
15. GitHub bug scan, private repo create and download
16. FYP docs and report, hacker UI, online API key panel, expired IDs in database
17. Next.js + FastAPI web UI, phases 0 to 10: API (auth, read-only, chat SSE, career, approvals with tokens, ops, account), dashboard and pages, Ctrl+K search, error and 404 pages, empty states, static export served by FastAPI, multi-stage Dockerfile

## UI Upgrade Roadmap (Next.js + FastAPI)

Goal: a production-level SaaS UI (dashboard, AI assistant, tracker, approval center, automation, analytics) on top of the existing backend. Streamlit stays as a fallback until the new UI is complete. Existing MCP tools, agent and services are reused, not rewritten.

Stack: Next.js (App Router), TypeScript, Tailwind CSS, shadcn/ui, Lucide, Framer Motion, Recharts, TanStack Query, zod, next-themes, react-markdown. Backend: FastAPI + Pydantic, SSE for chat streaming, HttpOnly cookie sessions. Deployment: Next.js static export served by FastAPI in one Docker image.

Design rules: no fake data on screens, no green status without a real health check, apply and email sending stay off by default, real submits need a server-side approval token.

New backend data needed: saved_jobs, audit_log, scheduler_runs, conversations and messages tables. Not in v1: ATS score, salary filter, interview calendar, Screening/Offer/Withdrawn statuses (decide later).

| Phase | Work | Status |
|---|---|---|
| 0 | Node check, services inventory, UI spec | Done |
| 1 | FastAPI foundation: auth, health, read-only endpoints | Done (tests/test_api.py passes) |
| 2 | Next.js scaffold, design system, layout, login | Done (build passes, dashboard shows live API data) |
| 3 | Dashboard, Find Jobs, Job Matching, Application Tracker, Notifications | Verified in browser (Dashboard, Find Jobs, Matching, Tracker, Notifications) |
| 4 | AI Assistant with streaming and chat history | Done (tested in browser) |
| 5 | Resume Analyzer, Documents, Interviews and Follow-ups | Done (tested in browser) |
| 6 | Approval Center and server-side approval tokens | Done (tested; chat real-submit tools locked; follow-up send goes through approvals) |
| 7 | Automation Center, Integration Health, Audit Logs, Analytics | Verified in browser (Automation, Analytics, Test buttons); scheduler last-run tracking added |
| 8 | Profile, Settings (key panel), GitHub Assistant, Help | Done (API tests pass; verified in browser) |
| 9 | Global search, empty and error states, mobile polish | Done (Ctrl+K search, error and 404 pages, empty states, mobile view verified in browser) |
| 10 | Tests, Docker multi-stage build, final README, deploy verify | Partly done: tests and README finished; multi-stage Dockerfile written but Docker build and Render deploy were skipped by decision |

Phase log (completed steps are added here):
- Phase 0: services inventory done. Statuses kept as Queued, NeedsUser, Pending, Applied, Interview, Rejected, Selected for v1.
- Phase 1: app/api (auth.py, main.py) and tests/test_api.py added and passing. Run: uvicorn app.api.main:app --port 8000. Fixed Postgres integer vs boolean on notifications.is_read.
- Phase 2: web/ (Next.js, Tailwind v4): theme, sidebar, header, login, dashboard on real API data, placeholders for other pages. Needs @tailwindcss/postcss and web/postcss.config.mjs. Dev: uvicorn app.api.main:app --port 8000 and, in web/, npm run dev
- Phase 3: Find Jobs, Job Matching, Application Tracker (read-only board, 7 statuses), Notifications and a job detail panel, all on live API data. New endpoints: GET /api/jobs/{id}, POST /api/notifications/{id}/read. Status: verified in browser.
- Phase 4: app/api/chat.py (SSE streaming, conversations and messages tables), web/app/assistant/page.tsx. Test: python -m tests.test_chat_api. Browser test passed.
- Phase 5: app/api/career.py (resume, documents, interview prep, follow-up drafts), pages resume, documents, interviews. Test: python -m tests.test_phase5_api. Nothing is sent from these pages.
- Phase 6: app/api/approvals.py (one-time server-side approval tokens, 10 minute expiry, audit_log table), web/app/approvals/page.tsx. Email apply and career-page queue only. Test: python -m tests.test_approvals_api. Status: API test passes.
- Phase 7: app/api/ops.py (integration tests, automation flags and schedule, analytics), pages automation and analytics. Test: python -m tests.test_ops_api (passes). Scheduler last-run tracking added in the follow-up.
- Phase 6 follow-up: mcp_server.py real-submit paths (email apply, run_auto_apply, queue_career_apply, send_followup_email) refuse dry_run=false in chat; follow-up sending is an approval action. Test: python -m tests.test_phase6b_api.
- Phase 7 follow-up: scheduler.py records last run per job in the scheduler_runs table; shown in Automation Center.
- Phase 8: app/api/account.py (profile editor, key panel API, read-only GitHub endpoints), pages profile, settings, github, help. Test: python -m tests.test_account_api. Status: API test passes; verified in browser.
- Phase 9: web/components/global-search.tsx (Ctrl+K, pages and saved jobs, read-only), app/error.tsx, app/not-found.tsx, EmptyState used on tracker, matching, notifications and documents, mobile and accessibility CSS. Build passes. FastAPI serves web/out (static export) on the same port 8000.
- Phase 10: multi-stage Dockerfile (Node builds web/out, Python image serves API and UI with uvicorn on $PORT). Written, not yet built or deployed. The scheduler, worker and clip server are not started in the container.

## Remaining tasks

Code side: all done (push script excludes, test runner, ARCHITECTURE and DEMO_SCRIPT docs).

Needs you (real data):
1. Real resume and data/profile.json: upload a real text-based PDF or DOCX, remove data/uploads/my_resume_temp.pdf. Autopilot refuses while the [TEMP] line is in the resume. Check with `python -m tests.check_step20`.
2. Personal data scan and final private push: `python -m tests.personal_scan`, then `python -m tests.test_github_push`.
3. Later, stays unverified until tested on real data: email monitor, career-page apply, autopilot real submit, LinkedIn/Rozee/Mustakbil parsers.

Skipped by decision: Docker build and Render deploy, screenshots, FYP Word report.

## Repository structure

```text
jobpilot-ai/
|-- app/
|   |-- services/          (career, job, email, browser, GitHub, secrets services)
|   |-- agent.py
|   |-- clip_server.py
|   |-- config.py
|   |-- database.py
|   |-- llm.py
|   |-- mcp_server.py
|   |-- models.py
|   |-- scheduler.py
|   `-- worker.py
|-- data/                  (local only: database, profile, uploads, generated files)
|-- docs/                  (architecture, ethics, demo, test results, conclusion, report)
|-- tests/                 (tests and helper scripts)
|-- ui/                    (chatbot.py, theme.py, key_panel.py)
|-- .streamlit/            (theme config)
|-- Dockerfile
|-- requirements.txt
`-- README.md
```

## Final steps plan (step 18 onward)

Each step is done in order and tested before the next one starts.

| Step | Work | Test | Status |
|---|---|---|---|
| 18 | `.env.example`, `tests/preflight.py`, this plan | `python -m tests.preflight local` | Done |
| 19 | Fix the failed health-check item | `python -m tests.health_check` | Done (all OK) |
| 20 | Real resume and `data/profile.json` (remove the `[TEMP]` line) | Autopilot refuses until done | To do |
| 21 | Docker build and Render deploy | - | Skipped (decided not to do) |
| 22 | Cleanup example jobs, screenshots, FYP report (Word) | - | Skipped (decided not to do) |
| 23 | Personal data scan and final private GitHub push | `python -m tests.personal_scan`, `python -m tests.test_github_push` | To do |

Preflight: `python -m tests.preflight local` checks the safety flags, `.gitignore` and required files. `python -m tests.preflight online` also requires APP_PASSWORD, SECRETS_KEY, CANDIDATE_NAME and a Postgres DATABASE_URL.

## Auto-start on PC login (step 24)

`scripts/run_jobpilot.ps1` starts the API + web UI (http://127.0.0.1:8010) and the scheduler hidden in the background and restarts them if they crash. Logs are in `logs/` (supervisor.log, api.*.log, scheduler.*.log).

| Command | Purpose |
|---|---|
| `.\scripts\install_autostart.ps1` | Adds a Startup shortcut so JobPilot starts when you log in to Windows |
| `.\scripts\stop_jobpilot.ps1` | Stops the supervisor, API and scheduler |
| `.\scripts\set_env.ps1 -Key NAME -Value value` | Safely sets a value in .env (keeps existing values unless -Force) |
| `python -m tests.email_diag 20` | Checks IMAP login and the last 20 emails for decode problems; add `smtp` to send a test email |

Notes: it starts after you log in, not before. Scheduled jobs only run while the PC is on and awake. If the web page is blank, run `npm run build` once inside `web/`. Stop manual uvicorn or scheduler terminals first so ports and jobs are not doubled. Do not change SECRETS_KEY after keys were saved in the panel.

## Added steps

| Step | Work | Status |
|---|---|---|
| 24 | Auto-start on login with crash restart and logs | Done (API on port 8010 verified, logs clean) |
| 25 | Email monitor hardening, daily job email check | Done (real-email accuracy not verified yet) |
| 25b | Failed-job retry, multi-country search | Done |

## Port and missed-job catch-up (steps 24 and 25)

- Auto-start serves JobPilot on **http://127.0.0.1:8010**. Ports 8000 and 8001 are used by other local projects, so JobPilot avoids them. Change it with `.\scripts\run_jobpilot.ps1 -Port NNNN`.
- `scripts/stop_jobpilot.ps1` only stops processes that belong to this project folder.
- `.\scripts\install_autostart.ps1 -OpenBrowser` also opens the web page at login.
- The scheduler now has `coalesce=True` and `misfire_grace_time=3600`, so a job that is only a little late (for example after sleep) still runs.
- On scheduler start, `catch_up_jobs()` waits 45 seconds, then runs today's daily jobs that were missed while the PC was off (checked via the `scheduler_runs` table, one run per job per day). Disable with `CATCHUP_ENABLED=false` in `.env`.
- The earlier gap (a failed job counted as run for the day) was fixed in step 25b.

## Email monitor hardening (step 25)

`app/services/email_monitor.py` was rewritten (old copy: `email_monitor.py.bak`, git-ignored).

- Bank, social, newsletter and job-alert senders are skipped before anything is downloaded. A mail must also contain job-application wording before it goes to Gemini. Links are replaced with `<link>` first, so alert and account links never reach the model. Edit `BLOCKED_SENDERS` in the file to add more.
- Mailbox access is read-only (`BODY.PEEK`), so nothing is marked as read. Read emails are scanned too now (processed Message-IDs are skipped), so a mail opened on your phone is not missed. Use `fetch_unread_emails(include_read=False)` to go back to unread only.
- One bad email can no longer stop the whole run: unknown charsets, HTML-only bodies, a missing Message-ID and odd Gemini answers are handled per email.
- A mail that fails permanently 3 times is given up (`data/email_failures.json`). Gemini busy or quota errors (503/429) are not counted; after two in a row the run stops and tries again in 30 minutes.
- Test: `python -m tests.test_email_filter`

## Failed-job retry and search countries (step 25b)

- Daily jobs now re-raise their errors after printing them, so `scheduler_runs` records `raised` instead of `ran`.
- `run_missed_jobs()` runs 45 seconds after scheduler start and then every 60 minutes (job `retry_missed`). It runs today's daily jobs that were missed or failed, at most 3 tries per job per day, never two at once, and waits 45 minutes after a job's scheduled time so it does not collide with the normal run. `CATCHUP_ENABLED=false` turns it off.
- `SEARCH_COUNTRY` accepts several Indeed countries separated by commas (example: `United Arab Emirates,Saudi Arabia,Qatar`). One country failing does not stop the others. Check names with `python -m tests.check_search_settings`.
- Tests: `python -m tests.test_scheduler_catchup`, `python -m tests.test_email_filter`.

## Final status (2026-11-21)

- Done: steps 1 to 19, 24, 25 and 25b; FastAPI + Next.js web UI (phases 0 to 9); tests and preflight pass; all safety flags are off.
- Auto-start verified: JobPilot serves at http://127.0.0.1:8010 and logs are clean.
- Pending: real resume (step 20) and final private push (step 23).
- Not verified on real data: email monitor, career-page apply, autopilot, LinkedIn/Rozee/Mustakbil parsers.
- Skipped by decision: Render/Docker deploy, screenshots, FYP report.
