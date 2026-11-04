# JobPilot AI

Autonomous AI job search and application platform built with MCP Server and Agentic AI (Gemini).

## Features
1. Resume Analyzer
2. Job Search (Indeed working; LinkedIn/Google often blocked)
3. AI Job Matching (0-100 score)
4. Custom Resume and Cover Letter PDFs
5. Autonomous Apply (dry run by default, needs user authorization)
6. Human-in-the-Loop (CAPTCHA, OTP, login, questions)
7. Application Tracker
8. Interview Preparation
9. Email Monitoring (IMAP)
10. Notifications
11. Duplicate Job Detection
12. Daily Report

## Setup
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium

Create a .env file with: GEMINI_API_KEY, GEMINI_MODEL, AUTO_APPLY_ENABLED=false,
MATCH_THRESHOLD=80, SMTP_* and IMAP_* settings, SEARCH_TERM, SEARCH_LOCATION, SEARCH_COUNTRY.

## Run
streamlit run ui/chatbot.py
python -m app.scheduler   (optional)

## Safety rules
- Auto-apply is OFF by default (AUTO_APPLY_ENABLED=false).
- dry_run=True by default; real apply needs explicit user confirmation.
- Daily application limit (MAX_APPLICATIONS_PER_DAY).
- The scheduler never applies; it only searches, matches and notifies.
- Resume tailoring never invents skills or experience.
- Never commit .env or share API keys / app passwords.










venv\Scripts\activate

cd E:\MCP_SERVER_AGENT\jobpilot-ai









cd E:\MCP_SERVER_AGENT\jobpilot-ai
venv\Scripts\activate
streamlit run ui/chatbot.py










cd E:\MCP_SERVER_AGENT\jobpilot-ai
venv\Scripts\activate
start data\jobpilot_button.html
