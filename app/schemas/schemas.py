from datetime import datetime
from pydantic import BaseModel, Field
from app.models.models import JobStatus, DataFormat


class PipelineCreate(BaseModel):
    name: str = Field(max_length=150)
    description: str | None = None
    source_format: DataFormat
    schema_definition: dict = Field(
        description="Map of column_name -> expected_type (str, int, float, bool)"
    )
    transformation_rules: dict | None = Field(
        default=None,
        description="Optional rules: rename (dict), drop_columns (list), filter_nulls (list)"
    )
    created_by: str | None = None


class PipelineResponse(BaseModel):
    id: int
    name: str
    description: str | None
    source_format: DataFormat
    schema_definition: dict
    transformation_rules: dict | None
    active: bool
    created_by: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class JobResponse(BaseModel):
    id: int
    pipeline_id: int
    status: JobStatus
    source_filename: str | None
    total_rows: int | None
    processed_rows: int | None
    failed_rows: int | None
    error_message: str | None
    duration_seconds: float | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class JobSummary(BaseModel):
    job_id: int
    pipeline_name: str
    status: JobStatus
    total_rows: int
    processed_rows: int
    failed_rows: int
    success_rate_pct: float
    duration_seconds: float | None


class ValidationErrorResponse(BaseModel):
    id: int
    row_number: int | None
    column_name: str | None
    error_type: str
    message: str
    raw_value: str | None

    model_config = {"from_attributes": True}


class ProcessedRecordResponse(BaseModel):
    id: int
    job_id: int
    row_number: int
    data: dict
    created_at: datetime

    model_config = {"from_attributes": True}


class PipelineStats(BaseModel):
    pipeline_id: int
    pipeline_name: str
    total_jobs: int
    completed_jobs: int
    failed_jobs: int
    total_rows_processed: int
    avg_success_rate_pct: float
