from pathlib import Path

folders = [
    "app/services",
    "ui",
    "data/uploads",
    "data/generated",
    "tests",
]

files = [
    "app/__init__.py",
    "app/config.py",
    "app/llm.py",
    "app/database.py",
    "app/models.py",
    "app/mcp_server.py",
    "app/agent.py",
    "app/scheduler.py",
    "app/services/__init__.py",
    "app/services/resume_analyzer.py",
    "app/services/job_search.py",
    "app/services/job_matcher.py",
    "app/services/document_generator.py",
    "app/services/auto_apply.py",
    "app/services/human_in_loop.py",
    "app/services/tracker.py",
    "app/services/interview_prep.py",
    "app/services/email_monitor.py",
    "app/services/notifications.py",
    "app/services/duplicate_detector.py",
    "app/services/daily_report.py",
    "ui/chatbot.py",
]

for folder in folders:
    Path(folder).mkdir(parents=True, exist_ok=True)

for file in files:
    Path(file).touch()

print("Structure ready!")
