from datetime import datetime

from sqlalchemy import JSON, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True)
    file_path = Column(String(500))
    raw_text = Column(Text)                 # resume ka poora text
    skills = Column(JSON, default=list)     # ["Python", "SQL", ...]
    education = Column(JSON, default=list)
    experience = Column(JSON, default=list)
    missing_skills = Column(JSON, default=list)
    preferences = Column(JSON, default=dict)  # role, location, salary, etc.
    created_at = Column(DateTime, default=datetime.utcnow)


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True)
    title = Column(String(300))
    company = Column(String(300))
    location = Column(String(300))
    site = Column(String(50))               # linkedin, indeed, google
    job_url = Column(String(1000), unique=True)  # same URL dobara save nahi hoga
    description = Column(Text)
    match_score = Column(Float, default=0)  # 0-100
    match_details = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

    applications = relationship("Application", back_populates="job")


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True)
    job_id = Column(Integer, ForeignKey("jobs.id"))
    status = Column(String(30), default="Pending")  # Queued/NeedsUser/Pending/Applied/Interview/Rejected/Selected
    resume_path = Column(String(500))        # is job ke liye custom resume
    cover_letter_path = Column(String(500))
    notes = Column(Text, default="")
    applied_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    job = relationship("Job", back_populates="applications")


class HumanTask(Base):
    __tablename__ = "human_tasks"

    id = Column(Integer, primary_key=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=True)
    task_type = Column(String(30))          # captcha / otp / assessment / question
    message = Column(Text)                  # user ko kya karna hai
    status = Column(String(20), default="Pending")  # Pending / Done / Cancelled
    response = Column(Text, default="")     # user ka jawab (OTP, answer, etc.)
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True)
    kind = Column(String(30))        # new_jobs / interview / deadline / action_needed / info
    title = Column(String(300))
    message = Column(Text)
    is_read = Column(Integer, default=0)   # 0 = unread, 1 = read
    created_at = Column(DateTime, default=datetime.utcnow)