import os

from sqlalchemy import create_engine, text

from app import config  # .env load

url = os.getenv("NEON_URL", "").strip()
if not url:
    raise SystemExit(".env mein NEON_URL set karo")
if url.startswith("postgres://"):
    url = url.replace("postgres://", "postgresql://", 1)

engine = create_engine(url, pool_pre_ping=True)
with engine.connect() as conn:
    print("Connected:", conn.execute(text("SELECT 1")).scalar())
    print("Version  :", conn.execute(text("SELECT version()")).scalar()[:40])
