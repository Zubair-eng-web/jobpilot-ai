JobPilot AI

An AI career agent built with an MCP server and Gemini. It reads your resume, finds jobs, scores them, writes tailored CVs and cover letters, and applies only with your approval. You control it from a chatbot.

Last updated: 2026-11-07

What works today
Area	What it does
Resume	Extracts skills, education, experience and missing skills
Job discovery	Indeed, Remotive, Lever and Greenhouse boards, platform alert emails, Chrome "send to JobPilot" button
Matching	0-100 score per job, strict and honest
Documents	Tailored resume and cover letter PDFs, using only facts from your real resume
Apply	Email apply, career-page apply on your PC (you review before submit), optional autopilot (all off by default)
Human in the loop	CAPTCHA, OTP, login or unknown question: it stops, emails you, and moves to the next job
Tracking	Applied, Pending, Interview, Rejected, Selected, plus email monitor, notifications, daily report
Extras	Interview prep, duplicate detection, form filler with an answer bank (profile.json)
Alerts	Reads job-alert emails (Glassdoor, Indeed, Wellfound, Remotive; LinkedIn, Rozee, Mustakbil ready) and runs daily
GitHub agent	Trending and AI repos, summaries, safe ZIP download (code is never run), analysis, daily digest, safe private push

The agent has 33 MCP tools. Data lives in Neon Postgres (SQLite works as a fallback).

Status

Done and tested on my machine: everything in the table above.

Built, but not yet verified on real data:

Email monitor classification on real recruiter emails
Career-page apply on a real company form (only fake forms so far)
Autopilot real submit (only its safety rules are tested)
Render live deployment (to be confirmed)
LinkedIn, Rozee and Mustakbil alert emails (no emails seen yet, so the parser is untuned for them)

Still to do:

Complete the real resume and profile.json (autopilot refuses to run while the [TEMP] line is in the resume)
GitHub: download private repos, real bug detection
FYP report: architecture diagram, ethics section, test results, demo script
Steps log
Environment, libraries, folder structure
Config and Gemini wrapper (with retries)
Database and models (later moved to Neon Postgres)
Resume analyzer, job search, job matcher
Duplicate detector, document generator (rules against invented facts)
Tracker, human-in-the-loop, auto-apply with safety rules
Interview prep, notifications (SMTP), email monitor (IMAP), daily report
MCP server, agent, scheduler, Streamlit chatbot
Email apply (tested by sending to my own inbox)
Local worker: career-page apply, form filler, CAPTCHA and NeedsUser handling, autopilot rules
Profile answer bank and manual job add
Discovery from Remotive, Lever and Greenhouse; Chrome button (local clip server)
Password login, Neon Postgres, Dockerfile, private GitHub repo
GitHub agent (client, discovery, summary, download, analysis, digest, safe push, chat tools)
Platform registry and alert-email reader (junk-link filter, duplicate job IDs, location filter, daily scheduler, chat tools)
Problems we hit and how we solved them
Problem	Fix
Gemini model 404	Updated GEMINI_MODEL in .env
Gemini 503 and 429	Retries with waits, 4.5 s between calls on the free tier
LinkedIn and Google blocked scraping	Dropped scraping; use legal sources and alert emails
A fake placeholder URL was saved as a job	URL validation and cleanup scripts
Agent repeated old answers	Rule to always fetch fresh data, "new chat" button
min_score=0 was ignored	Fixed the MCP tool default (-1 means "use threshold")
Tool schema error on an argument called title	Fixed the schema cleaner
A test script ran a real apply when the flag was on	Tests now use dry runs; health check verifies all flags are off
Cover letters exaggerated skills	Stricter prompts (no "extensive", "proficient") and real name at the end
Google Custom Search API returned 403	Fallback: add company links manually
Alert emails: junk links, repeated jobs, US/UK jobs	Text filters, job-ID dedupe, location filter
Wrong Postgres driver	Installed psycopg[binary]
Safety rules
Auto-apply, email apply and autopilot are off by default (AUTO_APPLY_ENABLED, EMAIL_APPLY_ENABLED, AUTOPILOT_ENABLED).
Every apply starts with a dry run. Real submits need your clear confirmation.
No auto-apply on Indeed, LinkedIn, Glassdoor, Rozee, Mustakbil, Wellfound or Remotive (their terms of service). They are discovery only; you apply yourself.
CAPTCHA and bot detection are never bypassed. The agent stops and asks you.
The form filler never guesses. Unknown answers become a task for you. It never fills CNIC, passport, bank or password fields.
Resume tailoring never invents skills, experience or dates.
Downloaded GitHub code is read only, never run. Push to GitHub scans for secrets first and refuses public repos.
Secrets live only in .env (never committed). Alert-email links carry account codes, so they are never sent to the model.
Setup
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium

Create .env with these names (values are yours, never share them): GEMINI_API_KEY, GEMINI_MODEL, DATABASE_URL, APP_PASSWORD, SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, NOTIFY_EMAIL_TO, IMAP_HOST, IMAP_USER, IMAP_PASSWORD, GITHUB_TOKEN, CLIP_TOKEN, CLIP_PORT, AUTO_APPLY_ENABLED=false, EMAIL_APPLY_ENABLED=false, AUTOPILOT_ENABLED=false, MATCH_THRESHOLD, MAX_APPLICATIONS_PER_DAY.

Local data files (not on GitHub): data/profile.json, data/sources.json, data/platforms.json.

Run
streamlit run ui/chatbot.py      # chatbot
python -m app.scheduler          # daily jobs: search, alerts, reports, email check, GitHub digest
python -m app.worker             # career-page apply (PC only, browser visible)
python -m app.clip_server        # Chrome "send to JobPilot" button
python -m tests.health_check     # quick check of everything
Limits
Browser apply runs on a PC, not in the cloud. On Render only the chatbot runs.
Free Gemini allows about 15 requests per minute.
Every company form is different, so some applications end as "unconfirmed" and need you.
Alert emails give only a title and a link, so their relevance is a rough guess. Open the real job page and use the Chrome button for a real score.

Folder structure
```text
jobpilot-ai/
|-- app/
|   |-- services/
|   |   |-- alert_reader.py
|   |   |-- alert_reader.py.bak
|   |   |-- auto_apply.py
|   |   |-- auto_apply.py.bak
|   |   |-- career_apply.py
|   |   |-- daily_report.py
|   |   |-- discovery.py
|   |   |-- document_generator.py
|   |   |-- duplicate_detector.py
|   |   |-- email_apply.py
|   |   |-- email_monitor.py
|   |   |-- form_filler.py
|   |   |-- github_analysis.py
|   |   |-- github_client.py
|   |   |-- github_digest.py
|   |   |-- github_discovery.py
|   |   |-- github_download.py
|   |   |-- github_publish.py
|   |   |-- github_publish.py.bak
|   |   |-- github_summary.py
|   |   |-- human_in_loop.py
|   |   |-- interview_prep.py
|   |   |-- job_matcher.py
|   |   |-- job_search.py
|   |   |-- notifications.py
|   |   |-- platforms.py
|   |   |-- platforms.py.bak
|   |   |-- profile.py
|   |   |-- resume_analyzer.py
|   |   |-- tracker.py
|   |   `-- __init__.py
|   |-- agent.py
|   |-- agent.py.bak
|   |-- clip_server.py
|   |-- config.py
|   |-- database.py
|   |-- llm.py
|   |-- mcp_server.py
|   |-- mcp_server.py.bak
|   |-- models.py
|   |-- scheduler.py
|   |-- scheduler.py.bak
|   |-- worker.py
|   `-- __init__.py
|-- data/
|   |-- generated/
|   |-- repos/
|   |-- uploads/
|   |-- github_seen.json
|   |-- jobpilot.db
|   |-- jobpilot_button.html
|   |-- platforms.json
|   |-- processed_emails.txt
|   |-- profile.json
|   `-- sources.json
|-- tests/
|   |-- .gitkeep
|   |-- add_answer.py
|   |-- add_github_tools.py
|   |-- alert_status.py
|   |-- check_profile.py
|   |-- clean_alert_jobs.py
|   |-- cleanup_fake_job.py
|   |-- cleanup_job14.py
|   |-- cleanup_junk_jobs.py
|   |-- cleanup_test_data.py
|   |-- clip_server_smoke.py
|   |-- copy_to_neon.py
|   |-- create_neon_tables.py
|   |-- dedupe_publish.py
|   |-- diagnose_alerts.py
|   |-- diagnose_alerts2.py
|   |-- diagnose_alerts3.py
|   |-- diagnose_cse.py
|   |-- diagnose_discovery.py
|   |-- exclude_bak.py
|   |-- github_tools_block.txt
|   |-- health_check.py
|   |-- health_check.py.bak
|   |-- list_alert_senders.py
|   |-- make_button.py
|   |-- patch_alert_reader.py
|   |-- patch_daily_report.py
|   |-- patch_parser.py
|   |-- patch_search_pages.py
|   |-- patch_step4.py
|   |-- restrict_platforms.py
|   |-- set_profile.py
|   |-- step4_tools_block.txt
|   |-- test_agent.py
|   |-- test_alert_reader.py
|   |-- test_auto_apply.py
|   |-- test_autopilot.py
|   |-- test_block_handler.py
|   |-- test_career_apply.py
|   |-- test_clip_server.py
|   |-- test_config.py
|   |-- test_daily_report.py
|   |-- test_database.py
|   |-- test_discovery.py
|   |-- test_document_generator.py
|   |-- test_duplicate_detector.py
|   |-- test_email_apply.py
|   |-- test_email_apply_self.py
|   |-- test_email_monitor.py
|   |-- test_form_filler.py
|   |-- test_github.py
|   |-- test_github_analysis.py
|   |-- test_github_digest.py
|   |-- test_github_discovery.py
|   |-- test_github_download.py
|   |-- test_github_publish.py
|   |-- test_github_push.py
|   |-- test_github_summary.py
|   |-- test_human_in_loop.py
|   |-- test_interview_prep.py
|   |-- test_job_matcher.py
|   |-- test_job_search.py
|   |-- test_llm.py
|   |-- test_mcp_server.py
|   |-- test_models.py
|   |-- test_notifications.py
|   |-- test_platforms.py
|   |-- test_postgres.py
|   |-- test_real_apply.py
|   |-- test_resume_analyzer.py
|   |-- test_scheduler.py
|   |-- test_search_direct.py
|   `-- test_tracker.py
|-- ui/
|   `-- chatbot.py
|-- .dockerignore
|-- .gitignore
|-- Dockerfile
|-- README.md
|-- requirements.txt
|-- setup_structure.py
`-- test_setup.py
```






cd E:\MCP_SERVER_AGENT\jobpilot-ai
python -m venv venv
.\venv\Scripts\Activate.ps1



streamlit run ui/chatbot.py




## Update 2026-11-07
Added and wired as MCP tools (search_jobs_filtered, check_expired_jobs, list_stale_applications, generate_followup_email, create_github_repo):
- Advanced job filters: remote, onsite, internship, international (app/services/job_filters.py)
- Expired job detection (app/services/expiry.py, skips platforms that forbid scraping)
- Follow-up email generator (app/services/followup.py, draft only, never auto-sent)
- FYP docs: docs/ARCHITECTURE.md, docs/ETHICS.md, docs/DEMO_SCRIPT.md, docs/TEST_RESULTS.md
- python -m tests.run_all_tests generates the test results table
- Scheduler: daily expiry scan (06:30) and Monday follow-up reminder (stale applications, 7+ days)

## Note (2026-11-07)
- Testing uses a temporary resume (my_resume_temp.pdf). Real submits stay disabled until a real resume is added.
- profile.json is complete. Extra FYP docs: docs/CONCLUSION_FUTURE_WORK.md, docs/SCREENSHOTS_CHECKLIST.md
- Agent prompt rules added for the 5 new tools (drafts only, private repos only, confirm before create)
- Render: set CANDIDATE_NAME env var (profile.json is not in the image)
- GitHub read-only bug scan (github_scan_repo, app/services/github_bugscan.py): pattern scan, secrets masked, code never run
- Merged report: docs/FYP_REPORT.md (rebuild after tests with the report script)
