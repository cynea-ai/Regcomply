import uuid
from datetime import date, datetime, timezone
from sqlalchemy import select, func, and_, case
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.entity import Entity
from app.models.obligation import Obligation
from app.models.compliance_status import ComplianceStatus
from app.schemas.compliance import ComplianceSummary


async def auto_assess_entity(db: AsyncSession, entity_id: uuid.UUID) -> int:
    """Match obligations to entity based on jurisdiction + sector overlap. Returns count of new statuses created."""
    entity = await db.get(Entity, entity_id)
    if not entity:
        return 0

    # Find obligations whose sectors/entity_types overlap with the entity
    result = await db.execute(
        select(Obligation).where(
            Obligation.applicable_sectors.overlap(entity.sectors + entity.jurisdictions)
        )
    )
    obligations = result.scalars().all()

    # Also get obligations that have empty applicable_sectors (apply to all)
    result2 = await db.execute(
        select(Obligation).where(Obligation.applicable_sectors == [])
    )
    universal = result2.scalars().all()
    all_obligations = list(set(list(obligations) + list(universal)))

    # Check which ones already have statuses
    existing = await db.execute(
        select(ComplianceStatus.obligation_id).where(
            ComplianceStatus.entity_id == entity_id
        )
    )
    existing_ids = {row[0] for row in existing}

    count = 0
    for obl in all_obligations:
        if obl.id not in existing_ids:
            status = ComplianceStatus(
                entity_id=entity_id,
                obligation_id=obl.id,
                status="not_assessed",
                risk_score=_calculate_initial_risk(obl.severity),
            )
            db.add(status)
            count += 1

    await db.commit()
    return count


def _calculate_initial_risk(severity: str) -> int:
    return {"critical": 90, "high": 70, "medium": 45, "low": 20}.get(severity, 50)


async def get_compliance_summary(
    db: AsyncSession, entity_id: uuid.UUID
) -> ComplianceSummary:
    result = await db.execute(
        select(
            func.count(ComplianceStatus.id).label("total"),
            func.count(case((ComplianceStatus.status == "compliant", 1))).label("compliant"),
            func.count(case((ComplianceStatus.status == "non_compliant", 1))).label("non_compliant"),
            func.count(case((ComplianceStatus.status == "partially_compliant", 1))).label("partially_compliant"),
            func.count(case((ComplianceStatus.status == "in_progress", 1))).label("in_progress"),
            func.count(case((ComplianceStatus.status == "not_assessed", 1))).label("not_assessed"),
            func.avg(ComplianceStatus.risk_score).label("avg_risk"),
        ).where(ComplianceStatus.entity_id == entity_id)
    )
    row = result.one()
    total = row.total or 0
    compliant = row.compliant or 0
    rate = (compliant / total * 100) if total > 0 else 0.0

    return ComplianceSummary(
        total_obligations=total,
        compliant=compliant,
        non_compliant=row.non_compliant or 0,
        partially_compliant=row.partially_compliant or 0,
        in_progress=row.in_progress or 0,
        not_assessed=row.not_assessed or 0,
        compliance_rate=round(rate, 1),
        avg_risk_score=round(float(row.avg_risk), 1) if row.avg_risk else None,
    )


async def get_org_compliance_rate(db: AsyncSession, org_id: uuid.UUID) -> float:
    result = await db.execute(
        select(
            func.count(ComplianceStatus.id).label("total"),
            func.count(case((ComplianceStatus.status == "compliant", 1))).label("compliant"),
        )
        .join(Entity, ComplianceStatus.entity_id == Entity.id)
        .where(Entity.org_id == org_id)
    )
    row = result.one()
    total = row.total or 0
    compliant = row.compliant or 0
    return round((compliant / total * 100), 1) if total > 0 else 0.0
