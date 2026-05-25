from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.obligation import Obligation
from app.models.regulation import Regulation
from app.models.compliance_status import ComplianceStatus
from app.models.entity import Entity
from app.schemas.obligation import ObligationResponse, ObligationDetailResponse
from app.schemas.common import PaginatedResponse

router = APIRouter(prefix="/api/obligations", tags=["obligations"])


@router.get("", response_model=PaginatedResponse[ObligationResponse])
async def list_obligations(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    regulation_id: UUID | None = None,
    obligation_type: str | None = None,
    severity: str | None = None,
    sector: str | None = None,
    jurisdiction: str | None = None,
    q: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Obligation, Regulation).join(Regulation, Obligation.regulation_id == Regulation.id)
    count_query = select(func.count(Obligation.id)).join(Regulation, Obligation.regulation_id == Regulation.id)

    if regulation_id:
        query = query.where(Obligation.regulation_id == regulation_id)
        count_query = count_query.where(Obligation.regulation_id == regulation_id)
    if obligation_type:
        query = query.where(Obligation.obligation_type == obligation_type)
        count_query = count_query.where(Obligation.obligation_type == obligation_type)
    if severity:
        query = query.where(Obligation.severity == severity)
        count_query = count_query.where(Obligation.severity == severity)
    if sector:
        query = query.where(Obligation.applicable_sectors.any(sector))
        count_query = count_query.where(Obligation.applicable_sectors.any(sector))
    if jurisdiction:
        query = query.where(Regulation.jurisdiction == jurisdiction)
        count_query = count_query.where(Regulation.jurisdiction == jurisdiction)
    if q:
        query = query.where(Obligation.title.ilike(f"%{q}%") | Obligation.description.ilike(f"%{q}%"))
        count_query = count_query.where(Obligation.title.ilike(f"%{q}%") | Obligation.description.ilike(f"%{q}%"))

    total = (await db.execute(count_query)).scalar() or 0
    result = await db.execute(
        query.order_by(Obligation.severity.desc(), Obligation.title)
        .offset((page - 1) * per_page).limit(per_page)
    )
    rows = result.all()

    items = [
        ObligationResponse(
            id=obl.id, regulation_id=obl.regulation_id, title=obl.title,
            description=obl.description, obligation_type=obl.obligation_type,
            addressee=obl.addressee,
            severity=obl.severity, frequency=obl.frequency,
            deadline_rule=obl.deadline_rule,
            applicable_sectors=obl.applicable_sectors,
            applicable_entity_types=obl.applicable_entity_types,
            source_section=obl.source_section, source_text=obl.source_text,
            extraction_confidence=obl.extraction_confidence,
            regulation_title=reg.title,
            regulation_jurisdiction=reg.jurisdiction,
            created_at=obl.created_at,
        )
        for obl, reg in rows
    ]

    return PaginatedResponse(
        items=items, total=total, page=page, per_page=per_page,
        pages=(total + per_page - 1) // per_page if per_page > 0 else 0,
    )


@router.get("/{obligation_id}", response_model=ObligationDetailResponse)
async def get_obligation(
    obligation_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Obligation, Regulation)
        .join(Regulation, Obligation.regulation_id == Regulation.id)
        .where(Obligation.id == obligation_id)
    )
    row = result.one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Obligation not found")

    obl, reg = row

    # Count entities affected
    entity_count_result = await db.execute(
        select(func.count(ComplianceStatus.id))
        .join(Entity, ComplianceStatus.entity_id == Entity.id)
        .where(
            ComplianceStatus.obligation_id == obligation_id,
            Entity.org_id == user.org_id,
        )
    )
    entity_count = entity_count_result.scalar() or 0

    # Get compliance breakdown for this obligation across user's entities
    compliance_result = await db.execute(
        select(
            ComplianceStatus.status,
            func.count(ComplianceStatus.id).label("count"),
        )
        .join(Entity, ComplianceStatus.entity_id == Entity.id)
        .where(
            ComplianceStatus.obligation_id == obligation_id,
            Entity.org_id == user.org_id,
        )
        .group_by(ComplianceStatus.status)
    )
    compliance_breakdown = {row.status: row.count for row in compliance_result.all()}

    return ObligationDetailResponse(
        id=obl.id, regulation_id=obl.regulation_id, title=obl.title,
        description=obl.description, obligation_type=obl.obligation_type,
        addressee=obl.addressee,
        severity=obl.severity, frequency=obl.frequency,
        deadline_rule=obl.deadline_rule,
        applicable_sectors=obl.applicable_sectors,
        applicable_entity_types=obl.applicable_entity_types,
        source_section=obl.source_section, source_text=obl.source_text,
        extraction_confidence=obl.extraction_confidence,
        regulation_title=reg.title,
        regulation_jurisdiction=reg.jurisdiction,
        regulation_url=reg.url,
        regulation_reference=reg.reference_number,
        created_at=obl.created_at,
        affected_entities=entity_count,
        compliance_breakdown=compliance_breakdown,
    )
