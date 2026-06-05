from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.models import Pipeline
from app.schemas.schemas import PipelineCreate, PipelineResponse, PipelineStats
from app.services.etl_service import ETLService

router = APIRouter(prefix="/api/v1/pipelines", tags=["Pipelines"])


@router.get("", response_model=list[PipelineResponse])
async def list_pipelines(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Pipeline).where(Pipeline.active == True))
    return result.scalars().all()


@router.get("/{pipeline_id}", response_model=PipelineResponse)
async def get_pipeline(pipeline_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Pipeline).where(Pipeline.id == pipeline_id))
    p = result.scalar_one_or_none()
    if not p:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    return p


@router.post("", response_model=PipelineResponse, status_code=201)
async def create_pipeline(payload: PipelineCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Pipeline).where(Pipeline.name == payload.name))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Pipeline name already exists: {payload.name}")
    pipeline = Pipeline(**payload.model_dump())
    db.add(pipeline)
    await db.commit()
    await db.refresh(pipeline)
    return pipeline


@router.get("/{pipeline_id}/stats", response_model=PipelineStats)
async def get_stats(pipeline_id: int, db: AsyncSession = Depends(get_db)):
    return await ETLService(db).get_pipeline_stats(pipeline_id)


@router.delete("/{pipeline_id}", status_code=204)
async def deactivate_pipeline(pipeline_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Pipeline).where(Pipeline.id == pipeline_id))
    p = result.scalar_one_or_none()
    if not p:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    p.active = False
    await db.commit()
