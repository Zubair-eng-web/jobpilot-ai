# Ethics, Safety and Responsible AI

## 1. Human in the loop
Nothing is submitted without explicit user confirmation. Every apply starts as a dry run.
Auto-apply, email apply and autopilot are OFF by default.

## 2. Honesty of generated documents
The resume tailor and cover letter writer use only facts from the user's real resume.
They never invent skills, experience, dates or achievements. Exaggerating words
(for example "extensive", "proficient") are forbidden in prompts.

## 3. Respect for platform terms of service
LinkedIn, Indeed, Glassdoor, Rozee, Mustakbil, Wellfound and Remotive are used for
discovery only. The system never auto-applies there and never scrapes blocked sites.
Legal sources (public job boards, official APIs, user alert emails) are used instead.

## 4. No bypassing of security
CAPTCHA, OTP and bot detection are never bypassed. The agent stops, emails the user
and moves to the next job.

## 5. Privacy and data protection
- Secrets live only in .env and are never committed.
- Alert-email links contain account codes, so they are never sent to the LLM.
- The form filler never fills CNIC, passport, bank or password fields.
- Unknown form questions are never guessed; they become a task for the user.

## 6. Safe code handling (GitHub agent)
Downloaded repositories are read-only and never executed. Pushes scan for secrets first
and refuse public repositories.

## 7. Limitations and bias
- Match scores are an estimate, not a hiring decision.
- Alert emails contain only title and link, so relevance is approximate.
- LLM output can contain mistakes; the user must review every document.
- Free-tier rate limits can slow processing.

## 8. Accountability
All actions are logged in the database so the user can audit what the agent did.
