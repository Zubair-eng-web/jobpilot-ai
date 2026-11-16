# Conclusion and Future Work

## Conclusion
JobPilot AI shows that an AI agent can handle the repetitive parts of job hunting
(resume analysis, job discovery, scoring, tailored documents, tracking, follow-ups)
while keeping application actions user-reviewed by default. Enabling optional automation
can allow queued submissions without per-job confirmation. The system uses an MCP server
with 43 tools, Gemini for language tasks, and Neon Postgres with a SQLite fallback.

Main results:
- Resume analysis and honest 0-100 job scoring.
- Discovery from legal sources only (public boards, official APIs, alert emails).
- Tailored resume and cover letters that never invent facts.
- Human in the loop: CAPTCHA, OTP, login and unknown questions stop the agent.
- Safe defaults: apply and send flags are off. Chat-based actions use dry-run previews; enabling autopilot can submit queued jobs without per-job confirmation.
- New in this phase: advanced filters, expired job detection, follow-up drafts,
  private GitHub repo creation, daily expiry scan and weekly follow-up reminder.

## Limitations
- Real company forms vary, so some applications end as "unconfirmed".
- Browser apply runs only on a local PC.
- Alert emails carry only a title and link, so relevance is approximate.
- Free Gemini tier allows about 15 requests per minute.
- Current testing used a temporary resume, so real submits stay disabled.

## Future Work
1. Verify email monitor classification on real recruiter emails.
2. Test career-page apply on real company forms with the real resume.
3. Tune parsers for LinkedIn, Rozee and Mustakbil alert emails.
4. Deeper bug detection (static analysis tools) on top of the current pattern scan.
5. Write-access workflows (PR creation) with a scoped token.
6. Interview practice mode with scored answers.
7. Multi-user support and role-based access.
8. Mobile-friendly notifications.
