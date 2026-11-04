from app import config

print("Base dir:", config.BASE_DIR)
print("Model:", config.GEMINI_MODEL)
print("Database:", config.DATABASE_URL)
print("Threshold:", config.MATCH_THRESHOLD)
print("Auto apply:", config.AUTO_APPLY_ENABLED)
print("Validate:", config.validate_config())
