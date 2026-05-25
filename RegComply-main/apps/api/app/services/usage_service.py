"""Usage tracking service for billing hooks."""
import uuid
from datetime import date
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.usage import UsageRecord


async def track_usage(db: AsyncSession, org_id: uuid.UUID, metric: str, increment: int = 1):
    """Track a usage metric for an org. Upserts the daily counter."""
    today = date.today()

    result = await db.execute(
        select(UsageRecord).where(
            UsageRecord.org_id == org_id,
            UsageRecord.usage_date == today,
            UsageRecord.metric == metric,
        )
    )
    record = result.scalar_one_or_none()

    if record:
        record.count += increment
    else:
        record = UsageRecord(
            org_id=org_id,
            usage_date=today,
            metric=metric,
            count=increment,
        )
        db.add(record)

    await db.flush()


async def get_usage_summary(
    db: AsyncSession, org_id: uuid.UUID, days: int = 30
) -> dict[str, int]:
    """Get usage summary for the last N days."""
    from datetime import timedelta
    cutoff = date.today() - timedelta(days=days)

    result = await db.execute(
        select(UsageRecord.metric, UsageRecord.count)
        .where(
            UsageRecord.org_id == org_id,
            UsageRecord.usage_date >= cutoff,
        )
    )

    summary: dict[str, int] = {}
    for metric, count in result.all():
        summary[metric] = summary.get(metric, 0) + count

    return summary
