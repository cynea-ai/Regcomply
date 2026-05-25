import uuid
from datetime import date, datetime, timedelta, timezone
from sqlalchemy import select, func, case, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entity import Entity
from app.models.obligation import Obligation
from app.models.regulation import Regulation
from app.models.compliance_status import ComplianceStatus
from app.models.regulatory_change import RegulatoryChange
from app.models.alert import Alert
from app.schemas.dashboard import (
    DashboardSummary, DeadlineEntry, ChangeEntry, RiskMatrixEntry
)


async def get_dashboard_summary(db: AsyncSession, org_id: uuid.UUID) -> DashboardSummary:
    today = date.today()
    deadline_cutoff = today + timedelta(days=30)

    # Total entities
    entity_count = await db.execute(
        select(func.count(Entity.id)).where(Entity.org_id == org_id, Entity.is_active == True)
    )
    total_entities = entity_count.scalar() or 0

    # Total obligations for this org's entities
    obl_count = await db.execute(
        select(func.count(ComplianceStatus.id))
        .join(Entity, ComplianceStatus.entity_id == Entity.id)
        .where(Entity.org_id == org_id)
    )
    total_obligations = obl_count.scalar() or 0

    # Compliance rate
    comp_result = await db.execute(
        select(
            func.count(ComplianceStatus.id).label("total"),
            func.count(case((ComplianceStatus.status == "compliant", 1))).label("compliant"),
        )
        .join(Entity, ComplianceStatus.entity_id == Entity.id)
        .where(Entity.org_id == org_id)
    )
    comp_row = comp_result.one()
    compliance_rate = round(
        (comp_row.compliant / comp_row.total * 100) if comp_row.total > 0 else 0, 1
    )

    # Upcoming deadlines count
    deadline_count = await db.execute(
        select(func.count(ComplianceStatus.id))
        .join(Entity, ComplianceStatus.entity_id == Entity.id)
        .where(
            Entity.org_id == org_id,
            ComplianceStatus.due_date.isnot(None),
            ComplianceStatus.due_date <= deadline_cutoff,
            ComplianceStatus.due_date >= today,
            ComplianceStatus.status != "compliant",
        )
    )
    upcoming_deadlines = deadline_count.scalar() or 0

    # Recent changes (last 30 days)
    change_count = await db.execute(
        select(func.count(RegulatoryChange.id)).where(
            RegulatoryChange.detected_at >= datetime.now(timezone.utc) - timedelta(days=30)
        )
    )
    recent_changes = change_count.scalar() or 0

    # Critical alerts
    alert_count = await db.execute(
        select(func.count(Alert.id)).where(
            Alert.org_id == org_id,
            Alert.is_read == False,
            Alert.severity == "critical",
        )
    )
    critical_alerts = alert_count.scalar() or 0

    # Compliance by jurisdiction
    jurisdiction_data = {}
    entities_result = await db.execute(
        select(Entity).where(Entity.org_id == org_id, Entity.is_active == True)
    )
    entities = entities_result.scalars().all()
    for entity in entities:
        for j in entity.jurisdictions:
            if j not in jurisdiction_data:
                jurisdiction_data[j] = {"compliant": 0, "non_compliant": 0, "in_progress": 0, "not_assessed": 0}
            for cs in entity.compliance_statuses:
                key = cs.status if cs.status in jurisdiction_data[j] else "not_assessed"
                jurisdiction_data[j][key] = jurisdiction_data[j].get(key, 0) + 1

    # Risk distribution
    risk_result = await db.execute(
        select(
            func.count(case((ComplianceStatus.risk_score >= 80, 1))).label("critical"),
            func.count(case((and_(ComplianceStatus.risk_score >= 60, ComplianceStatus.risk_score < 80), 1))).label("high"),
            func.count(case((and_(ComplianceStatus.risk_score >= 30, ComplianceStatus.risk_score < 60), 1))).label("medium"),
            func.count(case((ComplianceStatus.risk_score < 30, 1))).label("low"),
        )
        .join(Entity, ComplianceStatus.entity_id == Entity.id)
        .where(Entity.org_id == org_id, ComplianceStatus.risk_score.isnot(None))
    )
    risk_row = risk_result.one()

    return DashboardSummary(
        total_entities=total_entities,
        total_obligations=total_obligations,
        compliance_rate=compliance_rate,
        upcoming_deadlines=upcoming_deadlines,
        recent_changes=recent_changes,
        critical_alerts=critical_alerts,
        compliance_by_jurisdiction=jurisdiction_data,
        risk_distribution={
            "critical": risk_row.critical or 0,
            "high": risk_row.high or 0,
            "medium": risk_row.medium or 0,
            "low": risk_row.low or 0,
        },
    )


async def get_upcoming_deadlines(
    db: AsyncSession, org_id: uuid.UUID, days: int = 30
) -> list[DeadlineEntry]:
    today = date.today()
    cutoff = today + timedelta(days=days)

    result = await db.execute(
        select(ComplianceStatus, Entity, Obligation)
        .join(Entity, ComplianceStatus.entity_id == Entity.id)
        .join(Obligation, ComplianceStatus.obligation_id == Obligation.id)
        .where(
            Entity.org_id == org_id,
            ComplianceStatus.due_date.isnot(None),
            ComplianceStatus.due_date >= today,
            ComplianceStatus.due_date <= cutoff,
            ComplianceStatus.status != "compliant",
        )
        .order_by(ComplianceStatus.due_date)
    )
    rows = result.all()

    return [
        DeadlineEntry(
            entity_name=entity.name,
            entity_id=entity.id,
            obligation_title=obligation.title,
            obligation_id=obligation.id,
            due_date=cs.due_date,
            days_remaining=(cs.due_date - today).days,
            status=cs.status,
            severity=obligation.severity,
        )
        for cs, entity, obligation in rows
    ]


async def get_recent_changes(db: AsyncSession, limit: int = 10) -> list[ChangeEntry]:
    result = await db.execute(
        select(RegulatoryChange, Regulation)
        .join(Regulation, RegulatoryChange.regulation_id == Regulation.id)
        .order_by(RegulatoryChange.detected_at.desc())
        .limit(limit)
    )
    rows = result.all()

    return [
        ChangeEntry(
            id=change.id,
            regulation_title=reg.title,
            regulation_id=reg.id,
            change_type=change.change_type,
            summary=change.summary,
            impact_level=change.impact_level,
            detected_at=change.detected_at,
        )
        for change, reg in rows
    ]


async def get_risk_matrix(db: AsyncSession, org_id: uuid.UUID) -> list[RiskMatrixEntry]:
    entities_result = await db.execute(
        select(Entity).where(Entity.org_id == org_id, Entity.is_active == True)
    )
    entities = entities_result.scalars().all()
    entries = []

    for entity in entities:
        comp_result = await db.execute(
            select(
                func.count(ComplianceStatus.id).label("total"),
                func.count(case((ComplianceStatus.status == "compliant", 1))).label("compliant"),
                func.count(case((ComplianceStatus.risk_score >= 80, 1))).label("critical"),
                func.avg(ComplianceStatus.risk_score).label("avg_risk"),
            ).where(ComplianceStatus.entity_id == entity.id)
        )
        row = comp_result.one()
        total = row.total or 0
        compliant = row.compliant or 0

        entries.append(RiskMatrixEntry(
            entity_id=entity.id,
            entity_name=entity.name,
            entity_type=entity.entity_type,
            jurisdictions=entity.jurisdictions,
            risk_score=round(float(row.avg_risk), 1) if row.avg_risk else 0,
            compliance_rate=round(compliant / total * 100, 1) if total > 0 else 0,
            total_obligations=total,
            critical_count=row.critical or 0,
        ))

    return sorted(entries, key=lambda e: e.risk_score, reverse=True)
