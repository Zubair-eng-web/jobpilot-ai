# JobPilot AI - Architecture

## Overview

JobPilot AI has two user interfaces on top of the same backend:

- **Web UI (main):** Next.js (static export) served by FastAPI on one port.
- **Streamlit chatbot (fallback):** the original interface, kept for local use.

Both use the same agent, MCP tools and services. Nothing is rewritten for the new UI.

```mermaid
flowchart TD
    U["User"] --> WEB["Web UI<br/>Next.js static export"]
    U --> ST["Streamlit chatbot<br/>fallback"]
    WEB --> API["FastAPI<br/>app/api"]
    API --> AG["Agent<br/>app/agent.py + Gemini"]
    ST --> AG
    AG --> MCP["MCP Server<br/>43 tools"]
    API --> SV["Services<br/>app/services"]
    MCP --> SV

    SV --> RA["Resume Analyzer"]
    SV --> JD["Job Discovery<br/>Indeed, Remotive, Lever, Greenhouse"]
    SV --> AL["Alert Email Reader<br/>IMAP"]
    SV --> JM["Job Matcher<br/>score 0-100"]
    SV --> DG["Document Generator<br/>Resume and Cover Letter PDF"]
    SV --> FU["Follow-up Generator"]
    SV --> EX["Expiry Checker"]
    SV --> GH["GitHub Agent<br/>read-only, safe push"]
    SV --> TR["Tracker and Daily Report"]

    API --> APR{"Approval Center<br/>one-time token"}
    DG --> APR
    APR -->|approved| EA["Email Apply<br/>SMTP"]
    APR -->|approved| CA["Career Page Apply<br/>Local Worker + Playwright"]
    CA -->|CAPTCHA, OTP, unknown| NU["Notify user and skip job"]

    SV --> DB[("Neon Postgres<br/>SQLite fallback")]
    API --> DB

    SCH["Scheduler<br/>daily jobs"] --> SV
    CLIP["Chrome button<br/>Clip Server"] --> DB
```

## Layers

| Layer | Components | Purpose |
|---|---|---|
| Interface | Next.js web UI, Streamlit chatbot, Chrome button | User control |
| API | FastAPI (app/api): auth, read-only data, chat (SSE), career, approvals, ops, account | One backend for the web UI |
| Intelligence | Gemini wrapper with retries | Analysis, matching, writing |
| Tools | MCP server (43 tools) | Standard tool interface for the agent |
| Services | app/services/* | Business logic |
| Storage | Neon Postgres or SQLite | Jobs, applications, logs, audit log, chat history |
| Automation | Scheduler, local worker | Daily tasks, browser apply (PC only) |

## Web UI pages

Dashboard, AI Assistant, Resume Analyzer, Find Jobs, Job Matching, Documents, Application Tracker, Approval Center, Interviews and Follow-ups, Notifications, GitHub Assistant, Automation Center, Analytics, My Profile, Settings (API key panel), Help. Global search with Ctrl+K.

## Safety design

- Real submits (email apply, career-page queue, follow-up send) need a server-side one-time approval token (10 minute expiry). Every decision is written to the audit log.
- In chat, real-submit tools refuse dry_run=false. Real actions go through the Approval Center.
- Apply and send switches are off by default.
- CAPTCHA, OTP, login and unknown questions stop the agent and notify the user.
- No auto-apply on Indeed, LinkedIn, Glassdoor, Rozee, Mustakbil, Wellfound, Remotive.
- The web UI never shows fake data or a green status without a real check.

## Deployment

Multi-stage Dockerfile: stage 1 builds the Next.js static export (web/out), stage 2 is a Python image that serves the API and the UI with uvicorn. The scheduler, worker and clip server run on the local PC, not in the container. A live Render deployment is not verified yet.
