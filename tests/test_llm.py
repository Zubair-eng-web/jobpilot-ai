from app.llm import generate_text, generate_json

print("--- Text test ---")
print(generate_text("Say hello to a job seeker in one line."))

print("\n--- JSON test ---")
result = generate_json(
    'Extract skills from: "I know Python, SQL and Docker". '
    'Return JSON like {"skills": ["..."]}'
)
print(result)
print("Type:", type(result))
