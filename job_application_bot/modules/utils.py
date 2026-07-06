"""
Utilities module for the Job Application Automation System.
Includes email validation, datetime parsing, and PDF resume generation.
"""

import re
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")

def validate_email(email: str) -> bool:
    """
    Validates if a string is a properly formatted email address.
    """
    if not isinstance(email, str):
        return False
    return bool(EMAIL_REGEX.match(email.strip()))

def parse_posted_time(posted_str: str, current_time: datetime) -> Optional[datetime]:
    """
    Parses various date/time formats from job postings into a datetime object.
    Supports standard datetime formats and relative times (e.g. "2 hours ago").
    
    Args:
        posted_str: The posted time string.
        current_time: The current datetime to anchor relative times.
        
    Returns:
        Optional[datetime]: The parsed datetime or None if parsing fails.
    """
    if not isinstance(posted_str, str):
        return None
        
    posted_str = posted_str.strip().lower()
    
    # Common standard datetime formats
    datetime_formats = (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%fZ",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y",
        "%m/%d/%Y %I:%M:%S %p",
        "%m/%d/%Y"
    )
    
    for fmt in datetime_formats:
        try:
            return datetime.strptime(posted_str, fmt)
        except ValueError:
            continue
            
    # Relative time expressions (e.g., "5 hours ago", "1 day ago", "30 mins ago")
    if "just now" in posted_str or "active now" in posted_str:
        return current_time
        
    if "yesterday" in posted_str:
        return current_time - timedelta(days=1)
        
    # Match pattern like "3 hours ago", "1 day ago", "45 mins ago"
    match = re.search(r"(\d+)\s*(hour|hr|minute|min|day|week|wk)s?\s*ago", posted_str)
    if match:
        val = int(match.group(1))
        unit = match.group(2)
        if "day" in unit:
            return current_time - timedelta(days=val)
        elif "hour" in unit or "hr" in unit:
            return current_time - timedelta(hours=val)
        elif "min" in unit:
            return current_time - timedelta(minutes=val)
        elif "week" in unit or "wk" in unit:
            return current_time - timedelta(weeks=val)
            
    logger.warning(f"Could not parse posted time string: '{posted_str}'")
    return None

def generate_dummy_pdf(output_path: Path) -> None:
    """
    Generates a dummy PDF resume for testing purposes.
    First tries to use reportlab. If reportlab is not available, writes a simple raw PDF string.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
        
        c = canvas.Canvas(str(output_path), pagesize=letter)
        c.setFont("Helvetica-Bold", 18)
        c.drawString(100, 730, "Yash - Senior Java Developer")
        c.setFont("Helvetica", 10)
        c.drawString(100, 715, "Email: yash@example.com | Phone: (123) 456-7890 | GitHub: github.com/yash")
        
        c.setStrokeColorRGB(0.7, 0.7, 0.7)
        c.setLineWidth(1)
        c.line(100, 705, 512, 705)
        
        c.setFont("Helvetica-Bold", 12)
        c.drawString(100, 685, "Professional Summary")
        c.setFont("Helvetica", 10)
        c.drawString(100, 670, "Experienced Java Developer with a strong background in building highly scalable,")
        c.drawString(100, 655, "secure, and modular applications using Spring Boot, Hibernate, microservices,")
        c.drawString(100, 640, "and Google Cloud Platform.")
        
        c.setFont("Helvetica-Bold", 12)
        c.drawString(100, 610, "Technical Skills")
        c.setFont("Helvetica", 10)
        c.drawString(100, 595, "Languages: Java, SQL, Python, JavaScript")
        c.drawString(100, 580, "Frameworks: Spring Boot, Spring Cloud, Hibernate, JUnit")
        c.drawString(100, 565, "Tools & Databases: Docker, PostgreSQL, Redis, Git, Maven, Gradle")
        
        c.setFont("Helvetica-Bold", 12)
        c.drawString(100, 535, "Professional Experience")
        c.setFont("Helvetica-Bold", 10)
        c.drawString(100, 520, "Senior Java Consultant | Enterprise Tech Corp (Contract, 2024 - Present)")
        c.setFont("Helvetica", 10)
        c.drawString(100, 505, "- Designed microservices handling 10k+ requests per second.")
        c.drawString(100, 490, "- Upgraded legacy systems to Spring Boot 3.x and Java 21, reducing latency by 20%.")
        
        c.setFont("Helvetica-Bold", 10)
        c.drawString(100, 465, "Software Engineer | Startup Solutions (2021 - 2024)")
        c.setFont("Helvetica", 10)
        c.drawString(100, 450, "- Built and deployed secure payment gateway integrations.")
        c.drawString(100, 435, "- Automated application pipelines, improving deployment speed by 40%.")
        
        c.save()
        logger.info(f"Generated professional dummy PDF resume using ReportLab at: {output_path}")
        
    except ImportError:
        # PDF 1.4 minimal specification fallback if reportlab is not installed
        pdf_content = (
            b"%PDF-1.4\n"
            b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
            b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << >> /Contents 4 0 R >>\nendobj\n"
            b"4 0 obj\n<< /Length 65 >>\n"
            b"stream\n"
            b"BT\n/F1 12 Tf\n70 700 Td\n(Yash - Senior Java Developer Resume Placeholder) Tj\nET\n"
            b"endstream\nendobj\n"
            b"xref\n0 5\n0000000000 65535 f\n"
            b"0000000009 00000 n\n"
            b"0000000056 00000 n\n"
            b"0000000111 00000 n\n"
            b"0000000212 00000 n\n"
            b"trailer\n<< /Size 5 /Root 1 0 R >>\n"
            b"startxref\n326\n"
            b"%%EOF\n"
        )
        with open(output_path, "wb") as f:
            f.write(pdf_content)
        logger.info(f"Generated basic dummy PDF resume at: {output_path} (ReportLab not installed)")
