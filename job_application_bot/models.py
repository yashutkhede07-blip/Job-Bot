"""
SQLAlchemy ORM models for Job and Application records.
Uses timezone-aware datetimes to avoid deprecation warnings.
"""

from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from database import Base


def _utcnow():
    """Returns current UTC time as a timezone-aware datetime."""
    return datetime.now(timezone.utc)


class Job(Base):
    """
    Represents a discovered job posting.
    """
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False, index=True)
    company = Column(String, nullable=False, index=True)
    location = Column(String, nullable=True)
    experience = Column(String, nullable=True)
    employment_type = Column(String, nullable=True)
    remote_type = Column(String, nullable=True)  # "Remote", "Hybrid", "Onsite"
    posted_time = Column(DateTime, nullable=False)
    job_url = Column(String, nullable=True)
    recruiter_name = Column(String, nullable=True)
    recruiter_email = Column(String, nullable=False, index=True)
    discovered_at = Column(DateTime, default=_utcnow)

    # Relationship back to application records
    applications = relationship(
        "Application", back_populates="job", cascade="all, delete-orphan"
    )


class Application(Base):
    """
    Tracks the execution status of application emails sent to recruiters.
    """
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    recruiter_email = Column(String, nullable=False, index=True)
    status = Column(String, nullable=False)  # "Success", "Failed", "Skipped", "Dry-Run Success"
    applied_at = Column(DateTime, default=_utcnow)
    retry_count = Column(Integer, default=0)
    error_message = Column(String, nullable=True)

    # Reference back to the associated job
    job = relationship("Job", back_populates="applications")
