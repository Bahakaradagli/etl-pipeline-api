import io
import time
import json
from datetime import datetime
import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException
from app.models.models import Pipeline, PipelineJob, ProcessedRecord, ValidationError, JobStatus
from app.schemas.schemas import JobSummary, PipelineStats
import logging

logger = logging.getLogger(__name__)

TYPE_CASTERS = {
    "int": int,
    "float": float,
    "str": str,
    "bool": lambda v: str(v).lower() in ("true", "1", "yes"),
}


class ETLService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def run_job(self, pipeline_id: int, file_bytes: bytes, filename: str) -> PipelineJob:
        pipeline = await self._get_pipeline(pipeline_id)

        job = PipelineJob(
            pipeline_id=pipeline.id,
            status=JobStatus.RUNNING,
            source_filename=filename,
            started_at=datetime.utcnow(),
        )
        self.db.add(job)
        await self.db.commit()
        await self.db.refresh(job)

        start = time.time()
        try:
            df = self._parse_file(file_bytes, pipeline.source_format, filename)
            df, errors = self._validate_and_transform(df, pipeline)

            job.total_rows = len(df) + len(errors)
            job.failed_rows = len(errors)
            job.processed_rows = len(df)

            # Persist validation errors
            for err in errors:
                self.db.add(ValidationError(job_id=job.id, **err))

            # Persist processed records
            for idx, row in df.iterrows():
                self.db.add(ProcessedRecord(
                    job_id=job.id,
                    row_number=int(idx) + 1,
                    data=row.to_dict(),
                ))

            job.status = JobStatus.COMPLETED
            logger.info("Job %d completed: %d rows processed, %d failed", job.id, job.processed_rows, job.failed_rows)

        except Exception as e:
            job.status = JobStatus.FAILED
            job.error_message = str(e)
            logger.error("Job %d failed: %s", job.id, str(e))

        finally:
            job.finished_at = datetime.utcnow()
            job.duration_seconds = round(time.time() - start, 3)
            await self.db.commit()
            await self.db.refresh(job)

        return job

    async def get_job_summary(self, job_id: int) -> JobSummary:
        result = await self.db.execute(
            select(PipelineJob, Pipeline.name)
            .join(Pipeline, PipelineJob.pipeline_id == Pipeline.id)
            .where(PipelineJob.id == job_id)
        )
        row = result.first()
        if not row:
            raise HTTPException(status_code=404, detail=f"Job not found: {job_id}")

        job, pipeline_name = row
        total = job.total_rows or 0
        processed = job.processed_rows or 0
        success_rate = round((processed / total * 100), 2) if total > 0 else 0.0

        return JobSummary(
            job_id=job.id,
            pipeline_name=pipeline_name,
            status=job.status,
            total_rows=total,
            processed_rows=processed,
            failed_rows=job.failed_rows or 0,
            success_rate_pct=success_rate,
            duration_seconds=job.duration_seconds,
        )

    async def get_pipeline_stats(self, pipeline_id: int) -> PipelineStats:
        pipeline = await self._get_pipeline(pipeline_id)

        result = await self.db.execute(
            select(
                func.count(PipelineJob.id).label("total"),
                func.sum(
                    (PipelineJob.status == JobStatus.COMPLETED).cast(type_=None)
                ).label("completed"),
                func.sum(
                    (PipelineJob.status == JobStatus.FAILED).cast(type_=None)
                ).label("failed"),
                func.coalesce(func.sum(PipelineJob.processed_rows), 0).label("total_rows"),
                func.avg(
                    (PipelineJob.processed_rows * 100.0) /
                    func.nullif(PipelineJob.total_rows, 0)
                ).label("avg_success"),
            ).where(PipelineJob.pipeline_id == pipeline_id)
        )
        row = result.one()

        return PipelineStats(
            pipeline_id=pipeline_id,
            pipeline_name=pipeline.name,
            total_jobs=row.total or 0,
            completed_jobs=int(row.completed or 0),
            failed_jobs=int(row.failed or 0),
            total_rows_processed=int(row.total_rows or 0),
            avg_success_rate_pct=round(float(row.avg_success or 0), 2),
        )

    def _parse_file(self, file_bytes: bytes, source_format, filename: str) -> pd.DataFrame:
        buf = io.BytesIO(file_bytes)
        fmt = source_format.value if hasattr(source_format, "value") else str(source_format)
        if fmt == "CSV":
            return pd.read_csv(buf)
        elif fmt == "TSV":
            return pd.read_csv(buf, sep="\t")
        elif fmt == "JSON":
            return pd.read_json(buf)
        else:
            raise ValueError(f"Unsupported format: {fmt}")

    def _validate_and_transform(self, df: pd.DataFrame, pipeline: Pipeline):
        schema: dict = pipeline.schema_definition
        rules: dict = pipeline.transformation_rules or {}
        errors = []
        valid_indices = []

        # Apply rename rules
        rename_map = rules.get("rename", {})
        if rename_map:
            df = df.rename(columns=rename_map)

        # Drop columns
        drop_cols = rules.get("drop_columns", [])
        df = df.drop(columns=[c for c in drop_cols if c in df.columns], errors="ignore")

        # Validate and cast each row
        for idx, row in df.iterrows():
            row_errors = []
            for col, expected_type in schema.items():
                if col not in df.columns:
                    row_errors.append({
                        "row_number": int(idx) + 1,
                        "column_name": col,
                        "error_type": "MISSING_COLUMN",
                        "message": f"Expected column '{col}' not found in data",
                        "raw_value": None,
                    })
                    continue

                raw = row[col]
                filter_nulls = rules.get("filter_nulls", [])
                if col in filter_nulls and (pd.isna(raw) or raw == ""):
                    row_errors.append({
                        "row_number": int(idx) + 1,
                        "column_name": col,
                        "error_type": "NULL_VALUE",
                        "message": f"Column '{col}' must not be null",
                        "raw_value": str(raw),
                    })
                    continue

                caster = TYPE_CASTERS.get(expected_type)
                if caster and not pd.isna(raw):
                    try:
                        df.at[idx, col] = caster(raw)
                    except (ValueError, TypeError):
                        row_errors.append({
                            "row_number": int(idx) + 1,
                            "column_name": col,
                            "error_type": "TYPE_CAST_ERROR",
                            "message": f"Cannot cast '{raw}' to {expected_type}",
                            "raw_value": str(raw),
                        })

            if row_errors:
                errors.extend(row_errors)
            else:
                valid_indices.append(idx)

        return df.loc[valid_indices], errors

    async def _get_pipeline(self, pipeline_id: int) -> Pipeline:
        result = await self.db.execute(select(Pipeline).where(Pipeline.id == pipeline_id, Pipeline.active == True))
        pipeline = result.scalar_one_or_none()
        if not pipeline:
            raise HTTPException(status_code=404, detail=f"Pipeline not found: {pipeline_id}")
        return pipeline
