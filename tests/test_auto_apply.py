from app.services.auto_apply import run_auto_apply

# Pehle normal threshold (80) par
print("Threshold 80:", run_auto_apply(dry_run=True))

# Phir min_score=0 se, taake dikhe flow kaam kar raha hai
result = run_auto_apply(dry_run=True, min_score=0)
for j in result["would_apply"]:
    print("Would apply:", j["score"], j["title"], "|", j["company"])
print("Skipped duplicates:", result["skipped_duplicates"])

print("Dry-run safety check:", run_auto_apply(dry_run=True, min_score=0))
