from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.regulation import Regulation
from app.models.obligation import Obligation
from app.models.regulatory_change import RegulatoryChange
from app.schemas.regulation import RegulationResponse, RegulationDetailResponse
from app.schemas.common import PaginatedResponse

router = APIRouter(prefix="/api/regulations", tags=["regulations"])


@router.get("", response_model=PaginatedResponse[RegulationResponse])
async def list_regulations(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    jurisdiction: str | None = None,
    sector: str | None = None,
    status: str | None = None,
    q: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Regulation)
    count_query = select(func.count(Regulation.id))

    if jurisdiction:
        query = query.where(Regulation.jurisdiction == jurisdiction)
        count_query = count_query.where(Regulation.jurisdiction == jurisdiction)
    if sector:
        query = query.where(Regulation.sectors.any(sector))
        count_query = count_query.where(Regulation.sectors.any(sector))
    if status:
        query = query.where(Regulation.status == status)
        count_query = count_query.where(Regulation.status == status)
    if q:
        query = query.where(Regulation.title.ilike(f"%{q}%"))
        count_query = count_query.where(Regulation.title.ilike(f"%{q}%"))

    total = (await db.execute(count_query)).scalar() or 0
    result = await db.execute(
        query.order_by(Regulation.title).offset((page - 1) * per_page).limit(per_page)
    )
    regulations = result.scalars().all()

    items = []
    for reg in regulations:
        obl_count = await db.execute(
            select(func.count(Obligation.id)).where(Obligation.regulation_id == reg.id)
        )
        items.append(RegulationResponse(
            id=reg.id, jurisdiction=reg.jurisdiction, source=reg.source,
            title=reg.title, reference_number=reg.reference_number,
            url=reg.url, effective_date=reg.effective_date,
            last_amended=reg.last_amended, status=reg.status,
            sectors=reg.sectors, summary=reg.summary,
            obligation_count=obl_count.scalar() or 0,
            created_at=reg.created_at,
        ))

    return PaginatedResponse(
        items=items, total=total, page=page, per_page=per_page,
        pages=(total + per_page - 1) // per_page if per_page > 0 else 0,
    )


@router.get("/{reg_id}", response_model=RegulationDetailResponse)
async def get_regulation(
    reg_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    reg = await db.get(Regulation, reg_id)
    if not reg:
        raise HTTPException(status_code=404, detail="Regulation not found")

    obl_count = await db.execute(
        select(func.count(Obligation.id)).where(Obligation.regulation_id == reg.id)
    )

    return RegulationDetailResponse(
        id=reg.id, jurisdiction=reg.jurisdiction, source=reg.source,
        title=reg.title, reference_number=reg.reference_number,
        url=reg.url, effective_date=reg.effective_date,
        last_amended=reg.last_amended, status=reg.status,
        sectors=reg.sectors, summary=reg.summary,
        full_text=reg.full_text,
        obligation_count=obl_count.scalar() or 0,
        created_at=reg.created_at,
    )


@router.get("/{reg_id}/obligations")
async def get_regulation_obligations(
    reg_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Obligation).where(Obligation.regulation_id == reg_id).order_by(Obligation.title)
    )
    obligations = result.scalars().all()
    return [
        {
            "id": str(o.id), "title": o.title, "description": o.description,
            "obligation_type": o.obligation_type, "severity": o.severity,
            "frequency": o.frequency, "deadline_rule": o.deadline_rule,
            "applicable_sectors": o.applicable_sectors,
            "source_section": o.source_section,
            "extraction_confidence": o.extraction_confidence,
        }
        for o in obligations
    ]


@router.get("/{reg_id}/changes")
async def get_regulation_changes(
    reg_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(RegulatoryChange)
        .where(RegulatoryChange.regulation_id == reg_id)
        .order_by(RegulatoryChange.detected_at.desc())
    )
    changes = result.scalars().all()
    return [
        {
            "id": str(c.id), "change_type": c.change_type,
            "summary": c.summary, "impact_level": c.impact_level,
            "detected_at": c.detected_at.isoformat(),
        }
        for c in changes
    ]
