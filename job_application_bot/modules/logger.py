"""
Logging configuration for the Job Application Automation System.
Sets up file and console handlers, and handles CSV logging of job submissions.
"""

import csv
import logging
import sys
from datetime import datetime
from pathlib import Path

import config


def setup_logging(log_level: int = logging.INFO) -> logging.Logger:
    """
    Configures logging to write both to a file and the console.
    Safely closes existing file handlers before replacing them.

    Args:
        log_level: The logging level to use (e.g. logging.INFO, logging.DEBUG)

    Returns:
        logging.Logger: The configured root logger.
    """
    logger = logging.getLogger()
    logger.setLevel(log_level)

    # Safely close and remove existing handlers to avoid ResourceWarning
    for handler in list(logger.handlers):
        try:
            handler.flush()
            handler.close()
        except Exception:
            pass
        logger.removeHandler(handler)

    # Create logs directory if not exists
    config.AUTOMATION_LOG_PATH.parent.mkdir(exist_ok=True, parents=True)

    # File Handler — Detailed logging
    file_formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s (%(filename)s:%(lineno)d): %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    try:
        file_handler = logging.FileHandler(config.AUTOMATION_LOG_PATH, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
    except IOError as e:
        print(
            f"Warning: Could not create log file at {config.AUTOMATION_LOG_PATH}: {e}",
            file=sys.stderr
        )

    # Console Handler — Simpler formatting for terminal output
    console_formatter = logging.Formatter("[%(levelname)s] %(message)s")
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    return logger


def log_application_to_csv(
    log_path: Path,
    recruiter: str,
    email: str,
    company: str,
    job_url: str,
    status: str
) -> None:
    """
    Appends a single job application record to the CSV log.
    Creates the CSV file with headers if it does not already exist.

    Args:
        log_path: Path to the CSV application log.
        recruiter: Name of the recruiter.
        email: Email address of the recruiter.
        company: Hiring company name.
        job_url: URL of the job posting.
        status: Status of the application (e.g., "Success", "Skipped", "Failed").
    """
    headers = ["Timestamp", "Recruiter", "Email", "Company", "Job URL", "Status"]
    file_exists = log_path.exists()

    log_path.parent.mkdir(exist_ok=True, parents=True)

    try:
        with open(log_path, mode="a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(headers)

            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            writer.writerow([
                timestamp,
                recruiter.strip(),
                email.strip(),
                company.strip(),
                job_url.strip(),
                status
            ])
    except Exception as e:
        logging.getLogger(__name__).error(
            f"Failed to write application status to CSV log {log_path}: {e}"
        )
