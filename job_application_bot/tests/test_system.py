"""
Integration and Unit Test Suite for the upgraded Job Application System.
Tests SQLAlchemy database models, filtering, background worker pipelines,
and FastAPI web endpoints using an isolated, temporary SQLite file database.
"""

import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add parent directory to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import models
from database import Base, get_db
from main import app
from modules.job_filter import query_filtered_jobs
from worker import run_application_pipeline

# Isolated database setup for testing (Temporary SQLite file database)
SQLALCHEMY_DATABASE_URL = "sqlite:///test_automation.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class TestEnterpriseSystem(unittest.TestCase):
    """
    Test suite for FastAPI, SQLAlchemy, and worker logic.
    """
    
    @classmethod
    def setUpClass(cls):
        # Create database tables
        Base.metadata.create_all(bind=engine)
        
    @classmethod
    def tearDownClass(cls):
        # Drop database tables and clean up the database file
        Base.metadata.drop_all(bind=engine)
        db_file = Path("test_automation.db")
        if db_file.exists():
            try:
                db_file.unlink()
            except OSError:
                pass
        
    def setUp(self):
        # Bind connection and start a transaction
        self.db = TestingSessionLocal()
        
        # Override FastAPI get_db dependency
        def override_get_db():
            try:
                yield self.db
            finally:
                pass
        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)
        
        # Clean database tables before each test
        self.db.query(models.Application).delete()
        self.db.query(models.Job).delete()
        self.db.commit()
        
        # Insert common mock data
        self.now = datetime.now()
        self.mock_jobs = [
            models.Job(
                title="Java Developer",
                company="TechCorp",
                location="London",
                experience="Senior",
                employment_type="Contract",
                remote_type="Remote",
                posted_time=self.now - timedelta(hours=2),
                recruiter_name="Alice",
                recruiter_email="alice@techcorp.com",
                job_url="http://url1"
            ),
            models.Job(
                title="Python Developer",
                company="DataSoft",
                location="New York",
                experience="Junior",
                employment_type="Full-Time",
                remote_type="Onsite",
                posted_time=self.now - timedelta(hours=4),
                recruiter_name="Bob",
                recruiter_email="bob@datasoft.com",
                job_url="http://url2"
            ),
            models.Job(
                title="Senior Java Developer",
                company="WebSystems",
                location="London",
                experience="Senior",
                employment_type="Contract",
                remote_type="Hybrid",
                posted_time=self.now - timedelta(hours=36),  # Older than 24h
                recruiter_name="Charlie",
                recruiter_email="charlie@websys.com",
                job_url="http://url3"
            )
        ]
        self.db.add_all(self.mock_jobs)
        self.db.commit()

    def tearDown(self):
        self.db.close()
        app.dependency_overrides.clear()
        
    def test_database_insertion(self):
        # Check that jobs were inserted successfully
        jobs_count = self.db.query(models.Job).count()
        self.assertEqual(jobs_count, 3)
        
    def test_advanced_filtering(self):
        # Filter for "Java Developer", "Contract", under 24 hours old
        jobs = query_filtered_jobs(
            db=self.db,
            title_query="Java Developer",
            emp_type_query="Contract",
            max_hours_ago=24,
            current_time=self.now
        )
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0].company, "TechCorp")
        
        # Filter for remote type and location
        jobs_remote = query_filtered_jobs(
            db=self.db,
            remote_query="Remote",
            location_query="London"
        )
        self.assertEqual(len(jobs_remote), 1)
        self.assertEqual(jobs_remote[0].title, "Java Developer")
        
        # Filter with old age limit
        jobs_old = query_filtered_jobs(
            db=self.db,
            title_query="Java Developer",
            max_hours_ago=48,
            current_time=self.now
        )
        self.assertEqual(len(jobs_old), 2)  # TechCorp and WebSystems (36 hours)

    def test_worker_pipeline_dry_run(self):
        # Run worker pipeline on Java Developer Contract jobs within 24h
        result = run_application_pipeline(
            db=self.db,
            title="Java Developer",
            emp_type="Contract",
            hours=24,
            dry_run=True,
            max_retries=3,
            resume_path=Path("dummy_resume.pdf") # Will generate automatically since dry_run
        )
        
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["sent"], 1) # TechCorp should match
        self.assertEqual(result["skipped"], 0)
        self.assertEqual(result["failed"], 0)
        
        # Verify application record was written to the database
        apps = self.db.query(models.Application).all()
        self.assertEqual(len(apps), 1)
        self.assertEqual(apps[0].status, "Dry-Run Success")
        self.assertEqual(apps[0].recruiter_email, "alice@techcorp.com")
        
        # Run again, verify duplicate checker skips it
        result_second = run_application_pipeline(
            db=self.db,
            title="Java Developer",
            emp_type="Contract",
            hours=24,
            dry_run=True
        )
        self.assertEqual(result_second["sent"], 0)
        self.assertEqual(result_second["skipped"], 1) # TechCorp skipped
        self.assertEqual(self.db.query(models.Application).count(), 2)

    def test_api_endpoints_stats_and_jobs(self):
        # Test GET /api/jobs
        response = self.client.get("/api/jobs?title=Java&hours=48")
        self.assertEqual(response.status_code, 200)
        jobs_json = response.json()
        self.assertEqual(len(jobs_json), 2)
        
        # Test GET /api/stats (should reflect 3 jobs, 0 applications)
        response_stats = self.client.get("/api/stats")
        self.assertEqual(response_stats.status_code, 200)
        stats = response_stats.json()
        self.assertEqual(stats["total_jobs_found"], 3)
        self.assertEqual(stats["emails_sent"], 0)
        
        # Trigger an application run through API /api/apply/run (simulated background)
        # We can run it synchronously in test context, but the API spawns background task.
        # Since it runs in background, we'll call worker directly to write stats,
        # then check stats endpoint again.
        run_application_pipeline(
            db=self.db,
            title="Python",
            emp_type="Full-Time",
            hours=24,
            dry_run=True
        )
        
        response_stats_after = self.client.get("/api/stats")
        stats_after = response_stats_after.json()
        self.assertEqual(stats_after["emails_sent"], 1)  # Bob's job applied
        
        # Test GET /api/applications list
        response_apps = self.client.get("/api/applications")
        self.assertEqual(response_apps.status_code, 200)
        apps = response_apps.json()
        self.assertEqual(len(apps), 1)
        self.assertEqual(apps[0]["company"], "DataSoft")
        self.assertEqual(apps[0]["status"], "Dry-Run Success")


if __name__ == "__main__":
    unittest.main()
