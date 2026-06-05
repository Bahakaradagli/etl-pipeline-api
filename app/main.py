from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.routers import pipelines, jobs
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title=settings.app_name,
    description="Schema-driven ETL pipeline API — ingest CSV/JSON/TSV files, validate, transform, and store results with full job tracking.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(pipelines.router)
app.include_router(jobs.router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": settings.app_name}
