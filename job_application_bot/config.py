"""
Configuration module for the Job Application Automation System.
Loads environment variables and establishes filesystem paths and database connections.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Base directory of the project
BASE_DIR = Path(__file__).resolve().parent

# Load environment variables from .env
load_dotenv(BASE_DIR / ".env")

# Email Configuration
EMAIL_ADDRESS: str = os.getenv("EMAIL_ADDRESS", "")

# Gmail API Credentials / Tokens
_client_secret_raw = os.getenv("CLIENT_SECRET", "credentials.json")
CLIENT_SECRET_PATH: Path = Path(_client_secret_raw)
if not CLIENT_SECRET_PATH.is_absolute():
    CLIENT_SECRET_PATH = BASE_DIR / CLIENT_SECRET_PATH

_token_path_raw = os.getenv("TOKEN_PATH", "token.json")
TOKEN_PATH: Path = Path(_token_path_raw)
if not TOKEN_PATH.is_absolute():
    TOKEN_PATH = BASE_DIR / TOKEN_PATH

# Candidate Resume
_resume_path_raw = os.getenv("RESUME_PATH", "resume/resume.pdf")
RESUME_PATH: Path = Path(_resume_path_raw)
if not RESUME_PATH.is_absolute():
    RESUME_PATH = BASE_DIR / RESUME_PATH

# Database Configuration
DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///data/automation.db")

# If SQLite is used and it's a relative path, resolve it relative to BASE_DIR
if DATABASE_URL.startswith("sqlite:///"):
    db_relative_path = DATABASE_URL[len("sqlite:///"):]
    db_path_obj = Path(db_relative_path)
    if not db_path_obj.is_absolute():
        db_path_obj = BASE_DIR / db_path_obj
    db_path_obj.parent.mkdir(exist_ok=True, parents=True)
    DATABASE_URL = f"sqlite:///{db_path_obj.as_posix()}"

# Logs Configuration
DATA_DIR: Path = BASE_DIR / "data"
JOBS_CSV_PATH: Path = DATA_DIR / "jobs.csv"
LOGS_DIR: Path = BASE_DIR / "logs"
AUTOMATION_LOG_PATH: Path = LOGS_DIR / "automation.log"

# Create standard directories if they don't exist
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)
RESUME_PATH.parent.mkdir(exist_ok=True)

# Default Filtering Rules
DEFAULT_TITLE_FILTER: str = "Java Developer"
DEFAULT_TYPE_FILTER: str = "Contract"
DEFAULT_LOCATION_FILTER: str = ""
DEFAULT_EXPERIENCE_FILTER: str = ""
DEFAULT_REMOTE_FILTER: str = ""
DEFAULT_HOURS_FILTER: int = 24
