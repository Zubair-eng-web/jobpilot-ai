from app.scheduler import build_scheduler, email_check_job

s = build_scheduler()
s.start()

print("Scheduled jobs:")
for job in s.get_jobs():
    print("-", job.id, "| next run:", job.next_run_time)

print("\nEmail check ek baar abhi chalate hain:")
email_check_job()

s.shutdown()
