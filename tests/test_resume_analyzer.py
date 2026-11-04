import json

from app.database import init_db
from app.services.resume_analyzer import process_resume

init_db()

result = process_resume(
    "data/uploads/my_resume.pdf",   # .docx hai to yahan naam badal do
    target_role="Python Developer",
)

print(json.dumps(result, indent=2, ensure_ascii=False))
