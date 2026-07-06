"""
Gmail Sender module for the Job Application Automation System.
Manages Google OAuth 2.0 authorization and Gmail API message construction and sending.
"""

import base64
import logging
import time
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any, Dict, List

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)

# Scopes needed for sending emails via Gmail API
SCOPES: List[str] = ["https://www.googleapis.com/auth/gmail.send"]

def get_gmail_service(client_secret_path: Path, token_path: Path) -> Any:
    """
    Authenticates the user and returns the Gmail API service instance.
    Handles token refreshing and initiating the local server auth flow if needed.
    
    Args:
        client_secret_path: Path to the credentials.json client secrets file.
        token_path: Path to store/retrieve the credentials token.json file.
        
    Returns:
        Gmail API service instance.
    """
    creds = None
    
    # Load existing token if it exists
    if token_path.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
            logger.debug("Successfully loaded credentials from token cache.")
        except Exception as e:
            logger.warning(f"Could not load credentials from {token_path}: {e}. Triggering re-authorization.")
            
    # Authenticate or refresh token
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                logger.info("Gmail credentials expired. Refreshing token...")
                creds.refresh(Request())
            except Exception as e:
                logger.error(f"Failed to refresh authorization token: {e}. Re-authenticating from scratch.")
                creds = None
                
        if not creds:
            if not client_secret_path.exists():
                raise FileNotFoundError(
                    f"Client secret credential file not found at: {client_secret_path}\n"
                    "Please set up Gmail API credentials and download the credentials.json file. "
                    "Refer to the README for step-by-step instructions."
                )
                
            logger.info("Initializing OAuth 2.0 local server flow. Please authorize via your browser.")
            flow = InstalledAppFlow.from_client_secrets_file(str(client_secret_path), SCOPES)
            creds = flow.run_local_server(port=0)
            
        # Save token for next execution
        try:
            token_path.parent.mkdir(exist_ok=True, parents=True)
            with open(token_path, "w") as token_file:
                token_file.write(creds.to_json())
            logger.info(f"Saved refreshed/new Gmail API token to: {token_path}")
        except Exception as e:
            logger.error(f"Failed to save authorization token to {token_path}: {e}")
            
    try:
        service = build("gmail", "v1", credentials=creds)
        return service
    except Exception as e:
        logger.critical(f"Failed to build Gmail service client: {e}")
        raise

def create_message_with_attachment(
    sender: str,
    to: str,
    subject: str,
    body_text: str,
    body_html: str,
    resume_path: Path
) -> Dict[str, Any]:
    """
    Constructs an RFC-compliant MIME multipart message with alternative body text/HTML
    and a PDF attachment.
    
    Args:
        sender: Sender's email address.
        to: Recruiter's email address.
        subject: The subject line of the email.
        body_text: The plain text representation of the email body.
        body_html: The HTML representation of the email body.
        resume_path: Path to the PDF resume file.
        
    Returns:
        Dict[str, Any]: Dict containing the base64url encoded raw email string.
    """
    # Create the root message container
    # For email with text + html body AND attachment:
    # Outer container is 'mixed'
    # Inner container is 'alternative' (for text/plain vs text/html)
    # Plus a sibling MIMEBase for the PDF attachment
    outer_msg = MIMEMultipart("mixed")
    outer_msg["To"] = to
    outer_msg["From"] = sender
    outer_msg["Subject"] = subject
    
    # Create inner body alternative part
    inner_body = MIMEMultipart("alternative")
    part_plain = MIMEText(body_text, "plain", "utf-8")
    part_html = MIMEText(body_html, "html", "utf-8")
    inner_body.attach(part_plain)
    inner_body.attach(part_html)
    
    # Attach inner alternative body to outer mixed message
    outer_msg.attach(inner_body)
    
    # Attach PDF resume
    if resume_path and resume_path.exists():
        try:
            with open(resume_path, "rb") as f:
                attachment = MIMEBase("application", "pdf")
                attachment.set_payload(f.read())
                
            encoders.encode_base64(attachment)
            attachment.add_header(
                "Content-Disposition",
                "attachment",
                filename=resume_path.name
            )
            outer_msg.attach(attachment)
            logger.debug(f"Successfully attached PDF: {resume_path.name}")
        except Exception as e:
            logger.error(f"Error reading and encoding resume at {resume_path}: {e}")
            raise
    else:
        logger.warning(f"Resume path '{resume_path}' does not exist. Sending email WITHOUT attachment.")
        
    # Base64url encode the entire MIME message
    raw_bytes = outer_msg.as_bytes()
    encoded_message = base64.urlsafe_b64encode(raw_bytes).decode("utf-8")
    return {"raw": encoded_message}

def send_email(
    service: Any,
    sender: str,
    to: str,
    subject: str,
    body_text: str,
    body_html: str,
    resume_path: Path,
    max_retries: int = 3,
    backoff_factor: int = 2
) -> bool:
    """
    Sends an email using the Gmail API, retrying on transient errors with exponential backoff.
    
    Args:
        service: Google Gmail service client instance.
        sender: The sender's email address.
        to: The recipient's email address.
        subject: The email subject.
        body_text: The plain text email body.
        body_html: The HTML email body.
        resume_path: Path to the PDF resume attachment.
        max_retries: Max number of send attempts for transient failures.
        backoff_factor: Exponential backoff factor (seconds = backoff_factor ** attempt).
        
    Returns:
        bool: True if the email was sent successfully, False otherwise.
    """
    try:
        raw_msg = create_message_with_attachment(
            sender=sender,
            to=to,
            subject=subject,
            body_text=body_text,
            body_html=body_html,
            resume_path=resume_path
        )
    except Exception as e:
        logger.error(f"Failed to package email for {to}: {e}")
        return False
        
    for attempt in range(1, max_retries + 1):
        try:
            logger.debug(f"Sending email to {to} (Attempt {attempt}/{max_retries})...")
            service.users().messages().send(userId="me", body=raw_msg).execute()
            logger.info(f"Successfully sent application email to {to}.")
            return True
        except HttpError as error:
            logger.warning(f"Gmail API error on attempt {attempt} to {to}: {error}")
            
            # Identify transient errors: 429 (Too Many Requests), 500/503/504 (Server Errors)
            if error.resp.status in [429, 500, 503, 504]:
                if attempt < max_retries:
                    sleep_time = backoff_factor ** attempt
                    logger.info(f"Transient error encountered. Retrying in {sleep_time}s...")
                    time.sleep(sleep_time)
                else:
                    logger.error(f"Failed to send email to {to} after {max_retries} attempts.")
            else:
                # Permanent errors (e.g. 400 Bad Request, 403 Access Denied) should not be retried
                logger.error(f"Permanent Gmail API rejection when sending to {to}: {error}")
                break
        except Exception as e:
            logger.warning(f"Unexpected error on attempt {attempt} to {to}: {e}")
            if attempt < max_retries:
                sleep_time = backoff_factor ** attempt
                logger.info(f"Retrying in {sleep_time}s...")
                time.sleep(sleep_time)
            else:
                logger.error(f"Failed to send email to {to} after {max_retries} attempts.")
                
    return False
