from uuid import UUID
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.entity import Entity
from app.models.compliance_status import ComplianceStatus
from app.models.obligation import Obligation
from app.models.regulation import Regulation
from app.models.obligation_history import ObligationHistory
from app.schemas.compliance import ComplianceStatusResponse, ComplianceStatusUpdate, ComplianceSummary
from app.services.compliance_service import auto_assess_entity, get_compliance_summary

router = APIRouter(prefix="/api/entities/{entity_id}/compliance", tags=["compliance"])


@router.get("", response_model=list[ComplianceStatusResponse])
async def get_entity_compliance(
    entity_id: UUID,
    status_filter: str | None = Query(None, alias="status"),
    severity: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    entity = await db.get(Entity, entity_id)
    if not entity or entity.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Entity not found")

    query = (
        select(ComplianceStatus, Obligation, Regulation)
        .join(Obligation, ComplianceStatus.obligation_id == Obligation.id)
        .join(Regulation, Obligation.regulation_id == Regulation.id)
        .where(ComplianceStatus.entity_id == entity_id)
    )

    if status_filter:
        query = query.where(ComplianceStatus.status == status_filter)
    if severity:
        query = query.where(Obligation.severity == severity)

    result = await db.execute(query.order_by(Obligation.severity.desc(), Obligation.title))
    rows = result.all()

    return [
        ComplianceStatusResponse(
            id=cs.id, entity_id=cs.entity_id, obligation_id=cs.obligation_id,
            status=cs.status, risk_score=cs.risk_score, due_date=cs.due_date,
            last_assessed=cs.last_assessed, notes=cs.notes,
            evidence_links=cs.evidence_links,
            obligation_title=obl.title, obligation_type=obl.obligation_type,
            obligation_severity=obl.severity,
            regulation_title=reg.title, regulation_jurisdiction=reg.jurisdiction,
        )
        for cs, obl, reg in rows
    ]


@router.get("/summary", response_model=ComplianceSummary)
async def get_entity_compliance_summary(
    entity_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    entity = await db.get(Entity, entity_id)
    if not entity or entity.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Entity not found")
    return await get_compliance_summary(db, entity_id)


@router.patch("/{obligation_id}", response_model=ComplianceStatusResponse)
async def update_compliance_status(
    entity_id: UUID,
    obligation_id: UUID,
    req: ComplianceStatusUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    entity = await db.get(Entity, entity_id)
    if not entity or entity.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Entity not found")

    result = await db.execute(
        select(ComplianceStatus).where(
            ComplianceStatus.entity_id == entity_id,
            ComplianceStatus.obligation_id == obligation_id,
        )
    )
    cs = result.scalar_one_or_none()
    if not cs:
        raise HTTPException(status_code=404, detail="Compliance status not found")

    # Record audit history if status changed
    old_status = cs.status
    update_data = req.model_dump(exclude_unset=True)
    new_status = update_data.get("status", old_status)

    if new_status != old_status:
        history = ObligationHistory(
            entity_obligation_id=cs.id,
            changed_by=user.id,
            old_status=old_status,
            new_status=new_status,
            notes=update_data.get("notes"),
            changed_at=datetime.now(timezone.utc),
        )
        db.add(history)

    for field, value in update_data.items():
        setattr(cs, field, value)

    cs.last_assessed = datetime.now(timezone.utc)
    cs.assessed_by = user.id
    await db.commit()
    await db.refresh(cs)

    obl = await db.get(Obligation, cs.obligation_id)
    reg = await db.get(Regulation, obl.regulation_id) if obl else None

    return ComplianceStatusResponse(
        id=cs.id, entity_id=cs.entity_id, obligation_id=cs.obligation_id,
        status=cs.status, risk_score=cs.risk_score, due_date=cs.due_date,
        last_assessed=cs.last_assessed, notes=cs.notes,
        evidence_links=cs.evidence_links,
        obligation_title=obl.title if obl else None,
        obligation_type=obl.obligation_type if obl else None,
        obligation_severity=obl.severity if obl else None,
        regulation_title=reg.title if reg else None,
        regulation_jurisdiction=reg.jurisdiction if reg else None,
    )


@router.get("/{obligation_id}/history")
async def get_compliance_history(
    entity_id: UUID,
    obligation_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    entity = await db.get(Entity, entity_id)
    if not entity or entity.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Entity not found")

    cs_result = await db.execute(
        select(ComplianceStatus).where(
            ComplianceStatus.entity_id == entity_id,
            ComplianceStatus.obligation_id == obligation_id,
        )
    )
    cs = cs_result.scalar_one_or_none()
    if not cs:
        raise HTTPException(status_code=404, detail="Compliance status not found")

    result = await db.execute(
        select(ObligationHistory, User)
        .join(User, ObligationHistory.changed_by == User.id)
        .where(ObligationHistory.entity_obligation_id == cs.id)
        .order_by(ObligationHistory.changed_at.desc())
    )
    rows = result.all()

    return [
        {
            "id": str(h.id),
            "old_status": h.old_status,
            "new_status": h.new_status,
            "notes": h.notes,
            "changed_at": h.changed_at.isoformat(),
            "changed_by_name": u.name,
        }
        for h, u in rows
    ]


@router.post("/assess")
async def assess_entity(
    entity_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    entity = await db.get(Entity, entity_id)
    if not entity or entity.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Entity not found")

    count = await auto_assess_entity(db, entity_id)
    return {"message": f"Created {count} new compliance assessments", "new_assessments": count}
