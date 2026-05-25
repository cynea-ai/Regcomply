from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, case
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.entity import Entity
from app.models.compliance_status import ComplianceStatus
from app.schemas.entity import EntityCreate, EntityUpdate, EntityResponse
from app.schemas.common import PaginatedResponse
from app.services.compliance_service import auto_assess_entity

router = APIRouter(prefix="/api/entities", tags=["entities"])


@router.get("", response_model=PaginatedResponse[EntityResponse])
async def list_entities(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    jurisdiction: str | None = None,
    sector: str | None = None,
    q: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Entity).where(Entity.org_id == user.org_id, Entity.is_active == True)
    count_query = select(func.count(Entity.id)).where(Entity.org_id == user.org_id, Entity.is_active == True)

    if jurisdiction:
        query = query.where(Entity.jurisdictions.any(jurisdiction))
        count_query = count_query.where(Entity.jurisdictions.any(jurisdiction))
    if sector:
        query = query.where(Entity.sectors.any(sector))
        count_query = count_query.where(Entity.sectors.any(sector))
    if q:
        query = query.where(Entity.name.ilike(f"%{q}%"))
        count_query = count_query.where(Entity.name.ilike(f"%{q}%"))

    total = (await db.execute(count_query)).scalar() or 0
    result = await db.execute(
        query.order_by(Entity.name).offset((page - 1) * per_page).limit(per_page)
    )
    entities = result.scalars().all()

    items = []
    for entity in entities:
        comp_result = await db.execute(
            select(
                func.count(ComplianceStatus.id).label("total"),
                func.count(case((ComplianceStatus.status == "compliant", 1))).label("compliant"),
                func.avg(ComplianceStatus.risk_score).label("avg_risk"),
            ).where(ComplianceStatus.entity_id == entity.id)
        )
        row = comp_result.one()
        t = row.total or 0
        c = row.compliant or 0

        items.append(EntityResponse(
            id=entity.id,
            org_id=entity.org_id,
            name=entity.name,
            entity_type=entity.entity_type,
            jurisdictions=entity.jurisdictions,
            sectors=entity.sectors,
            is_active=entity.is_active,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            compliance_rate=round(c / t * 100, 1) if t > 0 else None,
            total_obligations=t,
            risk_score=round(float(row.avg_risk), 1) if row.avg_risk else None,
        ))

    return PaginatedResponse(
        items=items, total=total, page=page, per_page=per_page,
        pages=(total + per_page - 1) // per_page if per_page > 0 else 0,
    )


@router.post("", response_model=EntityResponse, status_code=201)
async def create_entity(
    req: EntityCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    entity = Entity(
        org_id=user.org_id,
        name=req.name,
        entity_type=req.entity_type,
        jurisdictions=req.jurisdictions,
        sectors=req.sectors,
        metadata_=req.metadata,
    )
    db.add(entity)
    await db.commit()
    await db.refresh(entity)

    # Auto-assess: match obligations to entity
    await auto_assess_entity(db, entity.id)

    return EntityResponse(
        id=entity.id, org_id=entity.org_id, name=entity.name,
        entity_type=entity.entity_type, jurisdictions=entity.jurisdictions,
        sectors=entity.sectors, is_active=entity.is_active,
        created_at=entity.created_at, updated_at=entity.updated_at,
    )


@router.get("/{entity_id}", response_model=EntityResponse)
async def get_entity(
    entity_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    entity = await db.get(Entity, entity_id)
    if not entity or entity.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Entity not found")

    comp_result = await db.execute(
        select(
            func.count(ComplianceStatus.id).label("total"),
            func.count(case((ComplianceStatus.status == "compliant", 1))).label("compliant"),
            func.avg(ComplianceStatus.risk_score).label("avg_risk"),
        ).where(ComplianceStatus.entity_id == entity.id)
    )
    row = comp_result.one()
    t = row.total or 0
    c = row.compliant or 0

    return EntityResponse(
        id=entity.id, org_id=entity.org_id, name=entity.name,
        entity_type=entity.entity_type, jurisdictions=entity.jurisdictions,
        sectors=entity.sectors, is_active=entity.is_active,
        created_at=entity.created_at, updated_at=entity.updated_at,
        compliance_rate=round(c / t * 100, 1) if t > 0 else None,
        total_obligations=t,
        risk_score=round(float(row.avg_risk), 1) if row.avg_risk else None,
    )


@router.patch("/{entity_id}", response_model=EntityResponse)
async def update_entity(
    entity_id: UUID, req: EntityUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    entity = await db.get(Entity, entity_id)
    if not entity or entity.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Entity not found")

    for field, value in req.model_dump(exclude_unset=True).items():
        if field == "metadata":
            setattr(entity, "metadata_", value)
        else:
            setattr(entity, field, value)

    await db.commit()
    await db.refresh(entity)

    return EntityResponse(
        id=entity.id, org_id=entity.org_id, name=entity.name,
        entity_type=entity.entity_type, jurisdictions=entity.jurisdictions,
        sectors=entity.sectors, is_active=entity.is_active,
        created_at=entity.created_at, updated_at=entity.updated_at,
    )


@router.delete("/{entity_id}", status_code=204)
async def delete_entity(
    entity_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    entity = await db.get(Entity, entity_id)
    if not entity or entity.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Entity not found")
    entity.is_active = False
    await db.commit()
