from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app import config

# SQLite ke liye ye option zaroori hai (multi-thread: Streamlit, scheduler)
connect_args = (
    {"check_same_thread": False} if config.DATABASE_URL.startswith("sqlite") else {}
)

# Engine = database se asli connection
engine = create_engine(
    config.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    pool_recycle=300,
)

# SessionLocal = har kaam ke liye naya session banane wali factory
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

# Base = saare tables (models.py) is class se inherit karenge
Base = declarative_base()


@contextmanager
def session_scope():
    """
    Safe session: kaam theek hua to commit, error aaya to rollback,
    aur end mein hamesha close. Use: with session_scope() as db: ...
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db():
    """Saare tables banata hai (agar pehle se na hon)."""
    from app import models  # noqa: F401  (taake tables register ho jayen)

    Base.metadata.create_all(bind=engine)