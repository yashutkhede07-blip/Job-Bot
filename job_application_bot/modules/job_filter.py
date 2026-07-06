"""
Job Filter module for the Job Application Automation System.
Queries and filters job records from the SQLite database using SQLAlchemy.
"""

import logging
from datetime import datetime, timedelta
from typing import List

from sqlalchemy import and_
from sqlalchemy.orm import Session

from models import Job

logger = logging.getLogger(__name__)

def query_filtered_jobs(
    db: Session,
    title_query: str = "",
    emp_type_query: str = "",
    location_query: str = "",
    experience_query: str = "",
    remote_query: str = "",
    max_hours_ago: int = 24,
    current_time: datetime = None
) -> List[Job]:
    """
    Performs a database query to find jobs matching search parameters.
    
    Args:
        db: SQLAlchemy session.
        title_query: Substring for the Job Title (case-insensitive).
        emp_type_query: Substring for the Employment Type (case-insensitive).
        location_query: Substring for the Job Location (case-insensitive).
        experience_query: Substring for Experience Level requirements (case-insensitive).
        remote_query: Substring for Remote/Hybrid/Onsite type (case-insensitive).
        max_hours_ago: Max age of the job posting in hours.
        current_time: Anchor datetime (defaults to now).
        
    Returns:
        List[Job]: List of matching Job ORM objects.
    """
    if current_time is None:
        current_time = datetime.now()
        
    logger.info("Building job filter query...")
    
    # Calculate posting time threshold
    time_threshold = current_time - timedelta(hours=max_hours_ago)
    
    # Base query: check posting time is within limits
    query = db.query(Job).filter(Job.posted_time >= time_threshold)
    
    # Case-insensitive substring matching using ilike
    if title_query and title_query.strip():
        query = query.filter(Job.title.ilike(f"%{title_query.strip()}%"))
        
    if emp_type_query and emp_type_query.strip():
        query = query.filter(Job.employment_type.ilike(f"%{emp_type_query.strip()}%"))
        
    if location_query and location_query.strip():
        query = query.filter(Job.location.ilike(f"%{location_query.strip()}%"))
        
    if experience_query and experience_query.strip():
        query = query.filter(Job.experience.ilike(f"%{experience_query.strip()}%"))
        
    if remote_query and remote_query.strip():
        query = query.filter(Job.remote_type.ilike(f"%{remote_query.strip()}%"))
        
    matched_jobs = query.all()
    logger.info(f"Database filter query matched {len(matched_jobs)} job(s).")
    return matched_jobs
