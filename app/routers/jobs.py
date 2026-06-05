from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.models import PipelineJob, ProcessedRecord, ValidationError
from app.schemas.schemas import JobResponse, JobSummary, ValidationErrorResponse, ProcessedRecordResponse
from app.services.etl_service import ETLService
from app.core.config import settings

router = APIRouter(prefix="/api/v1/jobs", tags=["Jobs"])


@router.post("/{pipeline_id}/run", response_model=JobResponse, status_code=201)
async def run_job(
    pipeline_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Upload a file and run it through the ETL pipeline."""
    content = await file.read()
    max_bytes = settings.max_file_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.max_file_size_mb}MB limit")
    return await ETLService(db).run_job(pipeline_id, content, file.filename or "upload")


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(job_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(PipelineJob).where(PipelineJob.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.get("/{job_id}/summary", response_model=JobSummary)
async def get_summary(job_id: int, db: AsyncSession = Depends(get_db)):
    """Return job statistics: success rate, duration, row counts."""
    return await ETLService(db).get_job_summary(job_id)


@router.get("/{job_id}/errors", response_model=list[ValidationErrorResponse])
async def get_errors(job_id: int, db: AsyncSession = Depends(get_db)):
    """Return all validation errors for a job."""
    result = await db.execute(select(ValidationError).where(ValidationError.job_id == job_id))
    return result.scalars().all()


@router.get("/{job_id}/records", response_model=list[ProcessedRecordResponse])
async def get_records(
    job_id: int,
    skip: int = 0,
    limit: int = Query(default=100, le=1000),
    db: AsyncSession = Depends(get_db),
):
    """Return successfully processed records for a job."""
    result = await db.execute(
        select(ProcessedRecord)
        .where(ProcessedRecord.job_id == job_id)
        .order_by(ProcessedRecord.row_number)
        .offset(skip).limit(limit)
    )
    return result.scalars().all()
