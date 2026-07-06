"""
Database connection and session management module using SQLAlchemy 2.0+.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

import config

# Create the SQLAlchemy engine.
# check_same_thread is only required for SQLite.
connect_args = {}
if config.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(config.DATABASE_URL, connect_args=connect_args)

# Session factory for database sessions
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Declarative base class for models (SQLAlchemy 2.0 style)
Base = declarative_base()


def get_db():
    """
    FastAPI dependency that provides a transactional database session context.
    Yields:
        Session: Active SQLAlchemy Session instance.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
