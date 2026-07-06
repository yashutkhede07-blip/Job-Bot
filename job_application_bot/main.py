"""
FastAPI application and REST API server for the Job Application Automation System.
Provides database initialization, API routes, and dashboard static file mapping.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import uvicorn
from fastapi import BackgroundTasks, Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func
from sqlalchemy.orm import Session

import config
import database
import models
from database import get_db
from modules.job_loader import load_jobs_csv
from worker import run_application_pipeline

# Initialize Logging
logger = logging.getLogger("job_application_bot.api")

# Initialize database tables
try:
    models.Base.metadata.create_all(bind=database.engine)
    logger.info("Database tables initialized successfully.")
except Exception as e:
    logger.critical(f"Failed to initialize database tables: {e}")
    raise

app = FastAPI(
    title="AutoJob Apply",
    description="AI-Powered Job Application Automation System",
    version="2.0.0"
)

# Mount static folder for assets
STATIC_DIR = Path(__file__).resolve().parent / "static"
STATIC_DIR.mkdir(exist_ok=True)
(STATIC_DIR / "css").mkdir(exist_ok=True)
(STATIC_DIR / "js").mkdir(exist_ok=True)

# App routes
@app.get("/")
def read_root():
    """
    Serves the dashboard front-end index page.
    """
    index_file = STATIC_DIR / "index.html"
    if not index_file.exists():
        # Create a basic index.html template on the fly if it's not present yet
        return {"message": "Web UI dashboard index.html is missing. Please create it under static/."}
    return FileResponse(index_file)


@app.get("/api/stats")
def get_stats(db: Session = Depends(get_db)):
    """
    Returns application performance counters and daily statistics for the dashboard UI.
    """
    try:
        total_jobs = db.query(models.Job).count()
        
        sent = db.query(models.Application).filter(
            models.Application.status.in_(["Success", "Dry-Run Success"])
        ).count()
        
        failed = db.query(models.Application).filter(
            models.Application.status == "Failed"
        ).count()
        
        duplicates = db.query(models.Application).filter(
            models.Application.status == "Skipped"
        ).count()
        
        # Group applications by day
        # func.date works perfectly on SQLite/PostgreSQL
        daily_query = db.query(
            func.date(models.Application.applied_at).label("day"),
            func.count(models.Application.id).label("count")
        ).group_by(func.date(models.Application.applied_at)).order_by("day").all()
        
        daily_stats = {row.day: row.count for row in daily_query}
        
        return {
            "total_jobs_found": total_jobs,
            "emails_sent": sent,
            "failed_applications": failed,
            "duplicate_applications": duplicates,
            "daily_statistics": daily_stats
        }
    except Exception as e:
        logger.error(f"Error fetching stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/jobs")
def get_jobs(
    title: Optional[str] = None,
    emp_type: Optional[str] = None,
    location: Optional[str] = None,
    experience: Optional[str] = None,
    remote: Optional[str] = None,
    hours: int = 24,
    db: Session = Depends(get_db)
):
    """
    Retrieves list of jobs from the database matching the filters.
    """
    from modules.job_filter import query_filtered_jobs
    try:
        jobs = query_filtered_jobs(
            db=db,
            title_query=title or "",
            emp_type_query=emp_type or "",
            location_query=location or "",
            experience_query=experience or "",
            remote_query=remote or "",
            max_hours_ago=hours
        )
        return jobs
    except Exception as e:
        logger.error(f"Error fetching jobs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/jobs/import")
def import_jobs(
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    """
    Imports job listings from an uploaded CSV file, or falls back to data/jobs.csv.
    """
    temp_file_path = None
    if file:
        try:
            # Save uploaded file temporarily
            temp_dir = Path(config.DATA_DIR)
            temp_file_path = temp_dir / f"uploaded_{int(datetime.now().timestamp())}.csv"
            with open(temp_file_path, "wb") as f:
                f.write(file.file.read())
            csv_path = temp_file_path
        except Exception as e:
            logger.error(f"Failed to save uploaded file: {e}")
            raise HTTPException(status_code=500, detail="Failed to save uploaded file.")
    else:
        csv_path = config.JOBS_CSV_PATH
        if not csv_path.exists():
            raise HTTPException(
                status_code=404, 
                detail="Default jobs.csv not found. Please upload a file."
            )
            
    try:
        imported_data = load_jobs_csv(csv_path)
        new_jobs_count = 0
        
        for job_dict in imported_data:
            # Avoid inserting exact duplicates if already present in jobs table
            # Check title, company, and recruiter email
            exists = db.query(models.Job).filter(
                models.Job.title == job_dict["title"],
                models.Job.company == job_dict["company"],
                models.Job.recruiter_email == job_dict["recruiter_email"]
            ).first()
            
            if not exists:
                new_job = models.Job(**job_dict)
                db.add(new_job)
                new_jobs_count += 1
                
        db.commit()
        
        # Cleanup temp file if created
        if temp_file_path and temp_file_path.exists():
            temp_file_path.unlink()
            
        return {
            "status": "success",
            "message": f"Successfully parsed CSV. Imported {new_jobs_count} new job listings.",
            "total_parsed": len(imported_data)
        }
    except Exception as e:
        logger.error(f"Failed to import jobs: {e}")
        db.rollback()
        if temp_file_path and temp_file_path.exists():
            temp_file_path.unlink()
        raise HTTPException(status_code=400, detail=f"CSV import failed: {str(e)}")


@app.post("/api/apply/run")
def run_applications(
    background_tasks: BackgroundTasks,
    title: str = "",
    emp_type: str = "",
    location: str = "",
    experience: str = "",
    remote: str = "",
    hours: int = 24,
    dry_run: bool = True,
    max_retries: int = 3,
    db: Session = Depends(get_db)
):
    """
    Triggers the job application runner as a background task.
    """
    # Verify client secret file exists if live send requested
    if not dry_run and not config.CLIENT_SECRET_PATH.exists():
        raise HTTPException(
            status_code=400,
            detail="Gmail OAuth API client secret credentials.json not found on server. "
                   "Run in dry-run mode or upload client secret first."
        )
        
    try:
        # Schedule the runner inside FastAPI background tasks to prevent API timeout
        background_tasks.add_task(
            run_application_pipeline,
            db=db,
            title=title,
            emp_type=emp_type,
            location=location,
            experience=experience,
            remote=remote,
            hours=hours,
            dry_run=dry_run,
            max_retries=max_retries
        )
        return {
            "status": "success",
            "message": "Application pipeline started in the background."
        }
    except Exception as e:
        logger.error(f"Failed to schedule application task: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to run: {str(e)}")


@app.get("/api/applications")
def get_applications(db: Session = Depends(get_db)):
    """
    Returns the log of application attempts, joining with job details.
    """
    try:
        results = db.query(models.Application).order_by(models.Application.applied_at.desc()).all()
        log_list = []
        for app in results:
            log_list.append({
                "id": app.id,
                "applied_at": app.applied_at.strftime("%Y-%m-%d %H:%M:%S"),
                "recruiter_email": app.recruiter_email,
                "status": app.status,
                "error_message": app.error_message,
                "job_title": app.job.title if app.job else "Unknown Job",
                "company": app.job.company if app.job else "Unknown Company",
                "job_url": app.job.job_url if app.job else ""
            })
        return log_list
    except Exception as e:
        logger.error(f"Error fetching application logs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Mount the entire static assets directory (for style.css and app.js)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
