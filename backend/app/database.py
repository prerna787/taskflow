"""
Database setup for TaskFlow.

Uses SQLite for zero-config local development (per submission guidelines,
nothing here requires a paid/external service). Swapping DATABASE_URL for
Postgres/MySQL later is a one-line change since we only use SQLAlchemy ORM
features that work across dialects.
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.environ.get("TASKFLOW_DATABASE_URL", "sqlite:///./taskflow.db")

# check_same_thread is only needed for SQLite (FastAPI may use the session
# across different threads within the same request lifecycle).
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """Shared FastAPI dependency: yields a DB session and always closes it.

    Reused across CRUD endpoints (Section 1), the sort/search endpoints
    (Section 2), and the quick-add endpoint (Section 3) — the same session
    logic is written once here and injected everywhere via Depends(get_db).
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
