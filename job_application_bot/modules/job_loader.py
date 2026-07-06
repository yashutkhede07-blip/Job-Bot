"""
Job Loader module for the Job Application Automation System.
Loads job postings from CSV and maps them to database-friendly formats.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

from modules.utils import parse_posted_time, validate_email

logger = logging.getLogger(__name__)

# Basic required columns for loading job postings
REQUIRED_COLUMNS = [
    "Job Title",
    "Company",
    "Recruiter Name",
    "Recruiter Email",
    "Employment Type",
    "Posted Time",
    "Job URL"
]

# Optional columns added in the enterprise upgrade
OPTIONAL_COLUMNS = [
    "Location",
    "Experience",
    "Remote/Hybrid/Onsite"
]

def load_jobs_csv(file_path: Path, current_time: datetime = None) -> List[Dict[str, Any]]:
    """
    Loads job records from a CSV file, parses the posted times, handles optional columns,
    and returns a list of dictionaries structured for the Job database model.
    
    Args:
        file_path: Path to the CSV file.
        current_time: Reference datetime to anchor relative times.
        
    Returns:
        List[Dict[str, Any]]: List of dictionary rows ready for DB ingestion.
        
    Raises:
        FileNotFoundError: If the CSV file does not exist.
        ValueError: If the CSV file is missing required columns.
    """
    if not file_path.exists():
        logger.error(f"Jobs CSV file not found at: {file_path}")
        raise FileNotFoundError(f"Jobs CSV file not found at: {file_path}")
        
    if current_time is None:
        current_time = datetime.now()
        
    logger.info(f"Importing jobs CSV from {file_path}...")
    
    try:
        df = pd.read_csv(file_path)
    except Exception as e:
        logger.error(f"Failed to read CSV file {file_path}: {e}")
        raise ValueError(f"Failed to read CSV file {file_path}: {e}")
        
    if df.empty:
        logger.warning(f"Jobs CSV file {file_path} is empty.")
        return []
        
    # Standardize column headers
    df.columns = [col.strip() for col in df.columns]
    
    # Verify required headers
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        error_msg = f"CSV file is missing required columns: {', '.join(missing_cols)}"
        logger.error(error_msg)
        raise ValueError(error_msg)
        
    jobs_list: List[Dict[str, Any]] = []
    
    for idx, row in df.iterrows():
        # Extracted values
        title = str(row["Job Title"]).strip()
        company = str(row["Company"]).strip()
        recruiter_name = str(row.get("Recruiter Name", "")).strip()
        recruiter_email = str(row.get("Recruiter Email", "")).strip()
        emp_type = str(row.get("Employment Type", "")).strip()
        posted_str = str(row.get("Posted Time", "")).strip()
        job_url = str(row.get("Job URL", "")).strip()
        
        # New optional columns
        location = str(row.get("Location", "")).strip() if "Location" in row else ""
        experience = str(row.get("Experience", "")).strip() if "Experience" in row else ""
        remote = str(row.get("Remote/Hybrid/Onsite", "")).strip() if "Remote/Hybrid/Onsite" in row else ""
        
        # Parse posted time string to datetime object. Default to current_time if parsing fails.
        parsed_dt = parse_posted_time(posted_str, current_time)
        if parsed_dt is None:
            logger.warning(f"Row {idx+2}: Could not parse Posted Time '{posted_str}'. Using current time.")
            parsed_dt = current_time
            
        jobs_list.append({
            "title": title,
            "company": company,
            "recruiter_name": recruiter_name if recruiter_name else None,
            "recruiter_email": recruiter_email,
            "employment_type": emp_type if emp_type else None,
            "posted_time": parsed_dt,
            "job_url": job_url if job_url else None,
            "location": location if location else None,
            "experience": experience if experience else None,
            "remote_type": remote if remote else None
        })
        
    logger.info(f"Loaded {len(jobs_list)} records from CSV.")
    return jobs_list
