from app.services.github_publish import push_project

plan = push_project()
print(plan)

if plan.get("dry_run"):
    ans = input("\nPrivate repo mein asli push karna hai? (yes/no): ").strip().lower()
    if ans == "yes":
        print(push_project(confirm=True))
    else:
        print("Cancel.")
