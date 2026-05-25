"""PDF/CSV export endpoints for compliance reports."""
from uuid import UUID
from datetime import date, datetime, timezone
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.entity import Entity
from app.models.compliance_status import ComplianceStatus
from app.models.obligation import Obligation
from app.models.regulation import Regulation
from app.services.compliance_service import get_compliance_summary

router = APIRouter(prefix="/api/entities/{entity_id}/export", tags=["export"])


@router.get("/csv")
async def export_compliance_csv(
    entity_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Export compliance status report as CSV."""
    entity = await db.get(Entity, entity_id)
    if not entity or entity.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Entity not found")

    result = await db.execute(
        select(ComplianceStatus, Obligation, Regulation)
        .join(Obligation, ComplianceStatus.obligation_id == Obligation.id)
        .join(Regulation, Obligation.regulation_id == Regulation.id)
        .where(ComplianceStatus.entity_id == entity_id)
        .order_by(Obligation.severity.desc(), Obligation.title)
    )
    rows = result.all()

    import csv
    output = BytesIO()
    import io
    text_output = io.TextIOWrapper(output, encoding="utf-8", newline="")
    writer = csv.writer(text_output)

    # Header
    writer.writerow([
        "Obligation", "Regulation", "Jurisdiction", "Type", "Severity",
        "Status", "Risk Score", "Due Date", "Notes",
    ])

    for cs, obl, reg in rows:
        writer.writerow([
            obl.title, reg.title, reg.jurisdiction, obl.obligation_type,
            obl.severity, cs.status, cs.risk_score or "",
            cs.due_date.isoformat() if cs.due_date else "",
            cs.notes or "",
        ])

    text_output.flush()
    text_output.detach()
    output.seek(0)

    filename = f"{entity.name.replace(' ', '_')}_compliance_{date.today().isoformat()}.csv"
    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/pdf")
async def export_compliance_pdf(
    entity_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Export compliance status report as a styled HTML document (print-ready PDF)."""
    entity = await db.get(Entity, entity_id)
    if not entity or entity.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Entity not found")

    summary = await get_compliance_summary(db, entity_id)

    result = await db.execute(
        select(ComplianceStatus, Obligation, Regulation)
        .join(Obligation, ComplianceStatus.obligation_id == Obligation.id)
        .join(Regulation, Obligation.regulation_id == Regulation.id)
        .where(ComplianceStatus.entity_id == entity_id)
        .order_by(Obligation.severity.desc(), Obligation.title)
    )
    rows = result.all()

    status_colors = {
        "compliant": "#22c55e",
        "non_compliant": "#ef4444",
        "partially_compliant": "#f59e0b",
        "in_progress": "#3b82f6",
        "not_assessed": "#6b7280",
        "not_applicable": "#9ca3af",
    }

    severity_colors = {
        "critical": "#ef4444",
        "high": "#f97316",
        "medium": "#f59e0b",
        "low": "#22c55e",
    }

    table_rows = ""
    for cs, obl, reg in rows:
        s_color = status_colors.get(cs.status, "#6b7280")
        sv_color = severity_colors.get(obl.severity, "#f59e0b")
        status_label = cs.status.replace("_", " ").title()
        table_rows += f"""
        <tr>
            <td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;font-size:13px;">{obl.title}</td>
            <td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;font-size:13px;">{reg.title}</td>
            <td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;font-size:13px;">{reg.jurisdiction}</td>
            <td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;font-size:13px;">
                <span style="color:{sv_color};font-weight:600;">{obl.severity.title()}</span>
            </td>
            <td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;font-size:13px;">
                <span style="background:{s_color};color:white;padding:2px 8px;border-radius:4px;font-size:11px;font-weight:600;">{status_label}</span>
            </td>
            <td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;font-size:13px;text-align:center;">{cs.risk_score or '—'}</td>
            <td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;font-size:13px;">{cs.due_date.isoformat() if cs.due_date else '—'}</td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Compliance Report - {entity.name}</title>
<style>
    @media print {{ body {{ margin: 0; }} @page {{ margin: 1cm; }} }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; color: #1f2937; margin: 20px; }}
    h1 {{ color: #111827; margin-bottom: 4px; }}
    .meta {{ color: #6b7280; font-size: 14px; margin-bottom: 20px; }}
    .stats {{ display: flex; gap: 16px; margin-bottom: 24px; flex-wrap: wrap; }}
    .stat {{ background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 8px; padding: 16px; min-width: 140px; }}
    .stat-value {{ font-size: 24px; font-weight: 700; color: #111827; }}
    .stat-label {{ font-size: 12px; color: #6b7280; margin-top: 4px; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th {{ text-align: left; padding: 10px 12px; background: #f3f4f6; font-size: 11px; text-transform: uppercase; color: #6b7280; font-weight: 600; border-bottom: 2px solid #e5e7eb; }}
    .footer {{ margin-top: 24px; padding-top: 12px; border-top: 1px solid #e5e7eb; font-size: 11px; color: #9ca3af; }}
</style>
</head>
<body>
<h1>Compliance Report</h1>
<div class="meta">
    <strong>{entity.name}</strong> ({entity.entity_type.replace('_', ' ').title()}) &mdash;
    Jurisdictions: {', '.join(entity.jurisdictions)} &mdash;
    Generated: {datetime.now(timezone.utc).strftime('%B %d, %Y')}
</div>

<div class="stats">
    <div class="stat">
        <div class="stat-value">{summary.total_obligations}</div>
        <div class="stat-label">Total Obligations</div>
    </div>
    <div class="stat">
        <div class="stat-value" style="color:#22c55e">{summary.compliance_rate}%</div>
        <div class="stat-label">Compliance Rate</div>
    </div>
    <div class="stat">
        <div class="stat-value" style="color:#22c55e">{summary.compliant}</div>
        <div class="stat-label">Compliant</div>
    </div>
    <div class="stat">
        <div class="stat-value" style="color:#ef4444">{summary.non_compliant}</div>
        <div class="stat-label">Non-Compliant</div>
    </div>
    <div class="stat">
        <div class="stat-value" style="color:#3b82f6">{summary.in_progress}</div>
        <div class="stat-label">In Progress</div>
    </div>
    <div class="stat">
        <div class="stat-value">{summary.avg_risk_score or '—'}</div>
        <div class="stat-label">Avg Risk Score</div>
    </div>
</div>

<table>
    <thead>
        <tr>
            <th>Obligation</th>
            <th>Regulation</th>
            <th>Jurisdiction</th>
            <th>Severity</th>
            <th>Status</th>
            <th style="text-align:center;">Risk</th>
            <th>Due Date</th>
        </tr>
    </thead>
    <tbody>
        {table_rows}
    </tbody>
</table>

<div class="footer">
    Generated by RegComply &mdash; AI-Powered Regulatory Compliance Platform &mdash;
    {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}
</div>
</body>
</html>"""

    return StreamingResponse(
        BytesIO(html.encode("utf-8")),
        media_type="text/html",
        headers={
            "Content-Disposition": f"inline; filename={entity.name.replace(' ', '_')}_compliance_{date.today().isoformat()}.html",
        },
    )
