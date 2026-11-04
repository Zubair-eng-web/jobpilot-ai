from app.services.profile import PROFILE_PATH, create_template, missing_fields

print("Nayi file bani:", create_template())
print("File:", PROFILE_PATH)
print("Abhi khali fields:", missing_fields())
