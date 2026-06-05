from datetime import datetime
from sqlalchemy import String, Integer, Boolean, DateTime, Text, JSON, Float, Enum as SAEnum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
import enum
from app.core.database import Base


class JobStatus(str, enum.Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class DataFormat(str, enum.Enum):
    CSV = "CSV"
    JSON = "JSON"
    TSV = "TSV"


class Pipeline(Base):
    __tablename__ = "pipelines"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    source_format: Mapped[DataFormat] = mapped_column(SAEnum(DataFormat), nullable=False)
    schema_definition: Mapped[dict] = mapped_column(JSON, nullable=False)  # expected columns + types
    transformation_rules: Mapped[dict | None] = mapped_column(JSON)  # rename, filter, cast rules
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[str | None] = mapped_column(String(150))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    jobs: Mapped[list["PipelineJob"]] = relationship(back_populates="pipeline", lazy="dynamic")


class PipelineJob(Base):
    __tablename__ = "pipeline_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    pipeline_id: Mapped[int] = mapped_column(ForeignKey("pipelines.id"), nullable=False, index=True)
    status: Mapped[JobStatus] = mapped_column(SAEnum(JobStatus), default=JobStatus.PENDING, index=True)
    source_filename: Mapped[str | None] = mapped_column(String(255))
    total_rows: Mapped[int | None] = mapped_column(Integer)
    processed_rows: Mapped[int | None] = mapped_column(Integer)
    failed_rows: Mapped[int | None] = mapped_column(Integer)
    error_message: Mapped[str | None] = mapped_column(Text)
    duration_seconds: Mapped[float | None] = mapped_column(Float)
    started_at: Mapped[datetime | None] = mapped_column(DateTime)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    pipeline: Mapped["Pipeline"] = relationship(back_populates="jobs")
    records: Mapped[list["ProcessedRecord"]] = relationship(back_populates="job", lazy="dynamic")
    validation_errors: Mapped[list["ValidationError"]] = relationship(back_populates="job", cascade="all, delete-orphan")


class ProcessedRecord(Base):
    __tablename__ = "processed_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("pipeline_jobs.id"), nullable=False, index=True)
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    data: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    job: Mapped["PipelineJob"] = relationship(back_populates="records")


class ValidationError(Base):
    __tablename__ = "validation_errors"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("pipeline_jobs.id"), nullable=False, index=True)
    row_number: Mapped[int | None] = mapped_column(Integer)
    column_name: Mapped[str | None] = mapped_column(String(100))
    error_type: Mapped[str] = mapped_column(String(100))
    message: Mapped[str] = mapped_column(Text)
    raw_value: Mapped[str | None] = mapped_column(Text)

    job: Mapped["PipelineJob"] = relationship(back_populates="validation_errors")
