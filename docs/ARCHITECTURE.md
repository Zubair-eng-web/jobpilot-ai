# JobPilot AI - Architecture

```mermaid
flowchart TD
    U[User] --> UI[Streamlit Chatbot<br/>ui/chatbot.py]
    UI --> AG[Agent<br/>app/agent.py + Gemini]
    AG --> MCP[MCP Server<br/>43 tools]

    MCP --> RA[Resume Analyzer]
    MCP --> JD[Job Discovery<br/>Indeed / Remotive / Lever / Greenhouse]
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

## Layers
| Layer | Components | Purpose |
|---|---|---|
| Interface | Streamlit chatbot, Chrome button | User control |
| Intelligence | Gemini LLM wrapper with retries | Analysis, matching, writing |
| Tools | MCP server | Standard tool interface for the agent |
| Services | app/services/* | Business logic |
| Storage | Neon Postgres / SQLite | Jobs, applications, logs |
| Automation | Scheduler, local worker | Daily tasks, browser apply (PC only) |

## Deployment
- Cloud (Render): chatbot only.
- Local PC: worker (browser apply), clip server, scheduler.
