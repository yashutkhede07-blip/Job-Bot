"""
Duplicate Checker module for the Job Application System.
Uses SQLAlchemy to query the database to prevent resending emails to recruiters.
"""

import logging
from sqlalchemy.orm import Session
from models import Application

logger = logging.getLogger(__name__)

def has_applied_to_recruiter(db: Session, email: str) -> bool:
    """
    Queries the database to check if an email has already been sent to a recruiter email.
    Matches case-insensitively.
    
    Args:
        db: SQLAlchemy database session.
        email: The recruiter's email address.
        
    Returns:
        bool: True if an application with status 'Success' or 'Dry-Run Success' exists,
              False otherwise.
    """
    if not email:
        return False
        
    email_clean = email.strip().lower()
    
    # Query for any applications that were successfully sent (or dry-run simulated) to this email
    existing_app = db.query(Application).filter(
        Application.recruiter_email.ilike(email_clean),
        Application.status.in_(["Success", "Dry-Run Success"])
    ).first()
    
    if existing_app:
        logger.debug(f"Duplicate check: Found existing successful application for {email_clean} (ID: {existing_app.id})")
        return True
        
    return False
