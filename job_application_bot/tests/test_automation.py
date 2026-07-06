"""
Pure Unit Test Suite for the Job Application Automation System.
Verifies helper functions, validators, and templates that do not require a database connection.
"""

import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

# Add parent directory to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules.email_template import generate_email
from modules.utils import parse_posted_time, validate_email


class TestUtils(unittest.TestCase):
    """Tests utility functions like email validation and time parsing."""
    
    def test_validate_email(self):
        self.assertTrue(validate_email("test@example.com"))
        self.assertTrue(validate_email("recruiter.name+job@sub.domain.org"))
        self.assertFalse(validate_email("plainaddress"))
        self.assertFalse(validate_email("email@domain"))
        self.assertFalse(validate_email("@domain.com"))
        self.assertFalse(validate_email(None))
        
    def test_parse_posted_time(self):
        now = datetime(2026, 7, 7, 12, 0, 0)
        
        # Test standard datetime strings
        dt_str = "2026-07-06 10:00:00"
        parsed = parse_posted_time(dt_str, now)
        self.assertEqual(parsed, datetime(2026, 7, 6, 10, 0, 0))
        
        # Test relative times
        self.assertEqual(parse_posted_time("just now", now), now)
        self.assertEqual(parse_posted_time("yesterday", now), now - timedelta(days=1))
        self.assertEqual(parse_posted_time("3 hours ago", now), now - timedelta(hours=3))
        self.assertEqual(parse_posted_time("1 day ago", now), now - timedelta(days=1))
        self.assertEqual(parse_posted_time("30 mins ago", now), now - timedelta(minutes=30))
        self.assertEqual(parse_posted_time("2 weeks ago", now), now - timedelta(weeks=2))
        
        # Test invalid/fallback
        self.assertIsNone(parse_posted_time("invalid text", now))


class TestEmailTemplate(unittest.TestCase):
    """Tests the email template generation."""
    
    def test_generate_email(self):
        email_data = generate_email(
            recruiter_name="Jane Doe",
            job_title="Java Developer Contract",
            company_name="Acme Corp",
            location="London",
            remote_type="Remote",
            experience="Senior",
            job_url="https://example.com/job/123"
        )

        # Verify subject
        self.assertIn("Application for Java Developer Contract Position at Acme Corp", email_data["subject"])

        # Verify plain text body contains recruiter name, job details, and extras
        self.assertIn("Dear Jane Doe,", email_data["body_text"])
        self.assertIn("Java Developer Contract position", email_data["body_text"])
        self.assertIn("London", email_data["body_text"])
        self.assertIn("Remote", email_data["body_text"])
        self.assertIn("Senior", email_data["body_text"])
        self.assertIn("https://example.com/job/123", email_data["body_text"])
        self.assertIn("Kind Regards,\nYash", email_data["body_text"])

        # Verify HTML body contains key rendered elements
        self.assertIn("Dear <strong>Jane Doe</strong>", email_data["body_html"])
        self.assertIn("Java Developer Contract", email_data["body_html"])
        self.assertIn("London", email_data["body_html"])
        self.assertIn("Remote", email_data["body_html"])
        self.assertIn("https://example.com/job/123", email_data["body_html"])
        self.assertIn("role-highlight", email_data["body_html"])

    def test_generate_email_no_optional_fields(self):
        """Email template should render cleanly even when optional fields are omitted."""
        email_data = generate_email(
            recruiter_name="Bob",
            job_title="Python Developer",
            company_name="DataCo",
        )
        self.assertIn("Dear <strong>Bob</strong>", email_data["body_html"])
        # No location/remote/experience table rows should appear
        self.assertNotIn("Location", email_data["body_html"])
        self.assertNotIn("View Full Job Posting", email_data["body_html"])


if __name__ == "__main__":
    unittest.main()
