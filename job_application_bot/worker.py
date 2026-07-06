"""
Worker module for the Job Application Automation System.
Coordinates the background processing of job application dispatches and database updates.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

from sqlalchemy.orm import Session

import config
from models import Job, Application
from modules.duplicate_checker import has_applied_to_recruiter
from modules.email_template import generate_email
from modules.gmail_sender import get_gmail_service, send_email
from modules.job_filter import query_filtered_jobs
from modules.logger import setup_logging
from modules.utils import validate_email, generate_dummy_pdf

logger = logging.getLogger("job_application_bot.worker")

def run_application_pipeline(
    db: Session,
    title: str = "",
    emp_type: str = "",
    location: str = "",
    experience: str = "",
    remote: str = "",
    hours: int = 24,
    dry_run: bool = True,
    max_retries: int = 3,
    resume_path: Path = None
) -> Dict[str, Any]:
    """
    Executes the job filter and application submission workflow.
    Reads matching jobs from the database, skips duplicates, and emails recruiters.
    Writes all log results directly to the database.
    
    Args:
        db: SQLAlchemy session.
        title: Job title search filter.
        emp_type: Employment type search filter.
        location: Job location filter.
        experience: Job experience filter.
        remote: Remote/Hybrid/Onsite filter.
        hours: Max age of posting in hours.
        dry_run: If True, do not call Gmail API.
        max_retries: Retry attempts on transient API failures.
        resume_path: Path to candidate PDF resume.
        
    Returns:
        Dict[str, Any]: Run statistics.
    """
    # Ensure logging is initialized
    setup_logging()
    
    if resume_path is None:
        resume_path = config.RESUME_PATH
        
    logger.info("Worker: Starting application runner...")
    
    # 1. Check resume PDF
    if not resume_path.exists():
        if dry_run:
            logger.info(f"Resume not found at {resume_path}. Generating dummy resume for dry-run...")
            generate_dummy_pdf(resume_path)
        else:
            msg = f"Resume PDF not found at: {resume_path}"
            logger.error(msg)
            return {"status": "error", "message": msg}
            
    # 2. Get Filtered Jobs from Database
    current_time = datetime.now()
    matched_jobs = query_filtered_jobs(
        db=db,
        title_query=title,
        emp_type_query=emp_type,
        location_query=location,
        experience_query=experience,
        remote_query=remote,
        max_hours_ago=hours,
        current_time=current_time
    )
    
    total_matched = len(matched_jobs)
    logger.info(f"Worker: Found {total_matched} matching jobs in database.")
    
    if total_matched == 0:
        return {
            "status": "success",
            "message": "No matching jobs found in database.",
            "sent": 0,
            "skipped": 0,
            "failed": 0
        }
        
    # 3. Setup Gmail API Service client if not dry-run
    gmail_service = None
    if not dry_run:
        try:
            logger.info("Worker: Initializing Gmail client API...")
            gmail_service = get_gmail_service(config.CLIENT_SECRET_PATH, config.TOKEN_PATH)
        except Exception as e:
            msg = f"Failed to initialize Gmail API client: {e}"
            logger.error(msg)
            return {"status": "error", "message": msg}
            
    sent_count = 0
    skipped_count = 0
    failed_count = 0
    
    # 4. Iterate and apply
    for job in matched_jobs:
        recruiter_email = job.recruiter_email.strip() if job.recruiter_email else ""
        recruiter_name = job.recruiter_name or "Hiring Manager"
        
        # Validation
        if not recruiter_email or not validate_email(recruiter_email):
            logger.error(f"Worker: Invalid email '{recruiter_email}' for job ID {job.id}.")
            app_log = Application(
                job_id=job.id,
                recruiter_email=recruiter_email,
                status="Failed",
                error_message="Invalid email address format."
            )
            db.add(app_log)
            failed_count += 1
            continue
            
        # Duplicate check (DB-based)
        if has_applied_to_recruiter(db, recruiter_email):
            logger.info(f"Worker: Already applied to recruiter email '{recruiter_email}'. Skipping.")
            app_log = Application(
                job_id=job.id,
                recruiter_email=recruiter_email,
                status="Skipped",
                error_message="Recruiter already contacted."
            )
            db.add(app_log)
            skipped_count += 1
            continue
            
        # Compose email using all available job/company data from the database
        email_data = generate_email(
            recruiter_name=recruiter_name,
            job_title=job.title,
            company_name=job.company,
            location=job.location,
            remote_type=job.remote_type,
            experience=job.experience,
            job_url=job.job_url,
        )
        
        # Dispatch
        if dry_run:
            logger.info(f"Worker: [DRY-RUN] Simulating application email to {recruiter_email}")
            app_log = Application(
                job_id=job.id,
                recruiter_email=recruiter_email,
                status="Dry-Run Success"
            )
            db.add(app_log)
            sent_count += 1
        else:
            logger.info(f"Worker: Sending application email to {recruiter_email}...")
            success = send_email(
                service=gmail_service,
                sender=config.EMAIL_ADDRESS,
                to=recruiter_email,
                subject=email_data["subject"],
                body_text=email_data["body_text"],
                body_html=email_data["body_html"],
                resume_path=resume_path,
                max_retries=max_retries
            )
            
            if success:
                app_log = Application(
                    job_id=job.id,
                    recruiter_email=recruiter_email,
                    status="Success"
                )
                db.add(app_log)
                sent_count += 1
            else:
                app_log = Application(
                    job_id=job.id,
                    recruiter_email=recruiter_email,
                    status="Failed",
                    error_message="Gmail API transmission failed."
                )
                db.add(app_log)
                failed_count += 1
                
    # Commit all application logs to database
    db.commit()
    logger.info(f"Worker: Completed pipeline. Sent: {sent_count}, Skipped: {skipped_count}, Failed: {failed_count}")
    
    return {
        "status": "success",
        "sent": sent_count,
        "skipped": skipped_count,
        "failed": failed_count
    }
