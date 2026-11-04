import os

from sqlalchemy import create_engine, inspect

from app import config  # .env load
from app.database import Base
from app import models  # noqa: F401  (tables register karne ke liye)

url = os.getenv("NEON_URL", "").strip()
if not url:
    raise SystemExit(".env mein NEON_URL set karo")
if url.startswith("postgres://"):
    url = url.replace("postgres://", "postgresql://", 1)

engine = create_engine(url, pool_pre_ping=True)
Base.metadata.create_all(bind=engine)
print("Neon ke tables:", sorted(inspect(engine).get_table_names()))
