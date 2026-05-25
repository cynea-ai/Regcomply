"""Seed reference data: jurisdictions and industries."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.jurisdiction import Jurisdiction, Industry


JURISDICTIONS = [
    {"code": "US", "name": "United States", "region": "North America"},
    {"code": "UK", "name": "United Kingdom", "region": "Europe"},
    {"code": "EU", "name": "European Union", "region": "Europe"},
]

INDUSTRIES = [
    {"code": "banking", "name": "Banking"},
    {"code": "fintech", "name": "Fintech"},
    {"code": "mining", "name": "Mining"},
    {"code": "legal", "name": "Legal Services"},
    {"code": "insurance", "name": "Insurance"},
    {"code": "healthcare", "name": "Healthcare"},
    {"code": "energy", "name": "Energy"},
    {"code": "technology", "name": "Technology"},
]


async def seed_jurisdictions(db: AsyncSession) -> int:
    """Seed jurisdictions if they don't exist. Returns count of inserted rows."""
    result = await db.execute(select(Jurisdiction))
    existing = {j.code for j in result.scalars().all()}

    count = 0
    for j in JURISDICTIONS:
        if j["code"] not in existing:
            db.add(Jurisdiction(**j))
            count += 1

    if count > 0:
        await db.commit()
    return count


async def seed_industries(db: AsyncSession) -> int:
    """Seed industries if they don't exist. Returns count of inserted rows."""
    result = await db.execute(select(Industry))
    existing = {i.code for i in result.scalars().all()}

    count = 0
    for i in INDUSTRIES:
        if i["code"] not in existing:
            db.add(Industry(**i))
            count += 1

    if count > 0:
        await db.commit()
    return count


async def seed_all_reference_data(db: AsyncSession) -> dict[str, int]:
    """Seed all reference data. Returns counts of inserted rows."""
    j_count = await seed_jurisdictions(db)
    i_count = await seed_industries(db)
    return {"jurisdictions": j_count, "industries": i_count}
