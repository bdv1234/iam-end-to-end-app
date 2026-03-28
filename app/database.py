"""
Database setup — SQLAlchemy engine, session factory, and declarative base.

This module configures the connection to MySQL 8 for persisting tasks.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import get_settings

settings = get_settings()

# ---- Engine ----
# pool_pre_ping=True keeps connections healthy (auto-reconnects stale ones)
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    echo=False,  # Set to True to see SQL queries in the console (useful for learning)
)

# ---- Session factory ----
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# ---- Declarative base ----
Base = declarative_base()


def get_db():
    """
    FastAPI dependency that provides a database session per request.

    Usage in a router:
        @router.get("/items")
        def list_items(db: Session = Depends(get_db)):
            ...

    The session is automatically closed after the request completes.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
