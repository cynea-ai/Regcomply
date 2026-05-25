"""Pipeline admin routes: trigger runs, view status, manual upload."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db, async_session
from app.dependencies import require_admin
from app.models.user import User
from app.models.regulation import Regulation
from app.models.obligation import Obligation
from app.models.pipeline_run import PipelineRun
from app.pipeline.orchestrator import run_pipeline, ingest_manual_regulation

router = APIRouter(prefix="/api/pipeline", tags=["pipeline"])


# ── Pipeline runs ─────────────────────────────────────────────────────────


class PipelineRunResponse(BaseModel):
    id: UUID
    source: str
    status: str
    regulations_fetched: int
    regulations_new: int
    regulations_updated: int
    obligations_extracted: int
    changes_detected: int
    errors: list | None
    started_at: str
    completed_at: str | None
    log: str | None

    model_config = {"from_attributes": True}


class PipelineTriggerRequest(BaseModel):
    source: str = "federal_register"
    extract: bool = True


class ManualUploadRequest(BaseModel):
    title: str
    text: str
    jurisdiction: str
    source: str = "Manual Upload"
    sectors: list[str] = []
    extract: bool = True


@router.get("/runs", response_model=list[PipelineRunResponse])
async def list_pipeline_runs(
    source: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    query = select(PipelineRun)
    if source:
        query = query.where(PipelineRun.source == source)
    result = await db.execute(
        query.order_by(PipelineRun.started_at.desc()).limit(limit)
    )
    runs = result.scalars().all()
    return [_run_to_response(r) for r in runs]


@router.get("/runs/{run_id}", response_model=PipelineRunResponse)
async def get_pipeline_run(
    run_id: UUID,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    run = await db.get(PipelineRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Pipeline run not found")
    return _run_to_response(run)


@router.post("/trigger", response_model=PipelineRunResponse)
async def trigger_pipeline(
    req: PipelineTriggerRequest,
    background_tasks: BackgroundTasks,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Trigger a pipeline run. Runs in the background."""
    if req.source not in ("federal_register", "legislation_uk", "eurlex"):
        raise HTTPException(status_code=400, detail="Invalid source")

    # Create initial run record
    run = PipelineRun(
        source=req.source,
        status="queued",
        started_at=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)

    # Run in background
    background_tasks.add_task(_run_pipeline_bg, run.id, req.source, req.extract)

    return _run_to_response(run)


async def _run_pipeline_bg(run_id: UUID, source: str, extract: bool):
    """Background task to run pipeline."""
    from datetime import datetime, timezone

    async with async_session() as db:
        run = await db.get(PipelineRun, run_id)
        if not run:
            return

        run.status = "running"
        run.started_at = datetime.now(timezone.utc)
        await db.commit()

        try:
            result = await run_pipeline(db, source=source, extract=extract)
            # Update our tracked run with results
            run = await db.get(PipelineRun, run_id)
            if run and result:
                run.status = result.status
                run.regulations_fetched = result.regulations_fetched
                run.regulations_new = result.regulations_new
                run.regulations_updated = result.regulations_updated
                run.obligations_extracted = result.obligations_extracted
                run.changes_detected = result.changes_detected
                run.errors = result.errors
                run.log = result.log
                run.completed_at = result.completed_at
                await db.commit()
        except Exception as e:
            run = await db.get(PipelineRun, run_id)
            if run:
                run.status = "failed"
                run.errors = [str(e)]
                run.completed_at = datetime.now(timezone.utc)
                await db.commit()


# ── Manual upload ─────────────────────────────────────────────────────────


@router.post("/upload")
async def upload_regulation(
    req: ManualUploadRequest,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Manually upload a regulation for extraction."""
    if not req.title or not req.text:
        raise HTTPException(status_code=400, detail="Title and text are required")

    reg, obl_count = await ingest_manual_regulation(
        db,
        title=req.title,
        text=req.text,
        jurisdiction=req.jurisdiction,
        source=req.source,
        sectors=req.sectors,
        extract=req.extract,
    )

    return {
        "regulation_id": str(reg.id),
        "title": reg.title,
        "obligations_extracted": obl_count,
        "message": f"Regulation uploaded. {obl_count} obligations extracted.",
    }


# ── Pipeline stats ────────────────────────────────────────────────────────


@router.get("/stats")
async def pipeline_stats(
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get pipeline statistics."""
    # Total regulations by source
    reg_by_jurisdiction = await db.execute(
        select(Regulation.jurisdiction, func.count(Regulation.id))
        .group_by(Regulation.jurisdiction)
    )
    jurisdiction_counts = {row[0]: row[1] for row in reg_by_jurisdiction}

    # Total obligations
    obl_count = await db.execute(select(func.count(Obligation.id)))

    # Last run per source
    last_runs = {}
    for source in ["federal_register", "legislation_uk", "eurlex", "manual"]:
        result = await db.execute(
            select(PipelineRun)
            .where(PipelineRun.source == source)
            .order_by(PipelineRun.started_at.desc())
            .limit(1)
        )
        run = result.scalar_one_or_none()
        if run:
            last_runs[source] = {
                "id": str(run.id),
                "status": run.status,
                "started_at": run.started_at.isoformat(),
                "regulations_fetched": run.regulations_fetched,
                "obligations_extracted": run.obligations_extracted,
            }

    return {
        "total_regulations": sum(jurisdiction_counts.values()),
        "regulations_by_jurisdiction": jurisdiction_counts,
        "total_obligations": obl_count.scalar() or 0,
        "last_runs": last_runs,
    }


def _run_to_response(run: PipelineRun) -> PipelineRunResponse:
    return PipelineRunResponse(
        id=run.id,
        source=run.source,
        status=run.status,
        regulations_fetched=run.regulations_fetched,
        regulations_new=run.regulations_new,
        regulations_updated=run.regulations_updated,
        obligations_extracted=run.obligations_extracted,
        changes_detected=run.changes_detected,
        errors=run.errors,
        started_at=run.started_at.isoformat() if run.started_at else "",
        completed_at=run.completed_at.isoformat() if run.completed_at else None,
        log=run.log,
    )
