"""Embedding generation and vector search for RAG copilot."""
import uuid
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.obligation import Obligation
from app.models.regulation import Regulation
from app.models.entity import Entity
from app.models.compliance_status import ComplianceStatus

settings = get_settings()


async def embed_text(content: str) -> list[float] | None:
    """Generate embedding for text using Anthropic's Voyager model via OpenAI-compatible endpoint,
    or fall back to a simple keyword vector."""
    if not content:
        return None

    # Try OpenAI embeddings if key is available
    if settings.OPENAI_API_KEY:
        try:
            import httpx
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/embeddings",
                    headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                    json={"model": settings.EMBEDDING_MODEL, "input": content[:8000]},
                )
                resp.raise_for_status()
                data = resp.json()
                return data["data"][0]["embedding"]
        except Exception as e:
            print(f"Embedding error: {e}")
            return None

    return None


async def embed_all_obligations(db: AsyncSession) -> int:
    """Embed all obligations that don't have embeddings yet. Returns count embedded."""
    result = await db.execute(
        select(Obligation).where(Obligation.embedding.is_(None))
    )
    obligations = result.scalars().all()

    count = 0
    for obl in obligations:
        text_to_embed = f"{obl.title}\n{obl.description}"
        if obl.source_section:
            text_to_embed += f"\nSection: {obl.source_section}"

        embedding = await embed_text(text_to_embed)
        if embedding:
            obl.embedding = embedding
            count += 1

    if count > 0:
        await db.commit()

    return count


async def vector_search(
    db: AsyncSession,
    query: str,
    limit: int = 8,
    entity_id: uuid.UUID | None = None,
    org_id: uuid.UUID | None = None,
) -> list[tuple[Obligation, Regulation, float]]:
    """Search obligations by vector similarity. Falls back to keyword search if no embeddings."""

    # Try vector search first
    query_embedding = await embed_text(query)

    if query_embedding:
        return await _vector_search_pgvector(db, query_embedding, limit, entity_id, org_id)

    # Fallback to enhanced keyword search
    return await _keyword_search(db, query, limit, entity_id, org_id)


async def _vector_search_pgvector(
    db: AsyncSession,
    embedding: list[float],
    limit: int,
    entity_id: uuid.UUID | None,
    org_id: uuid.UUID | None,
) -> list[tuple[Obligation, Regulation, float]]:
    """Perform pgvector cosine similarity search."""
    embedding_str = "[" + ",".join(str(f) for f in embedding) + "]"

    # Build the query with optional entity scoping
    sql = """
        SELECT o.id, o.embedding <=> :embedding::vector AS distance
        FROM obligations o
        WHERE o.embedding IS NOT NULL
    """

    if entity_id:
        sql += """
            AND o.id IN (
                SELECT cs.obligation_id FROM compliance_statuses cs
                WHERE cs.entity_id = :entity_id
            )
        """

    if org_id and not entity_id:
        sql += """
            AND o.id IN (
                SELECT cs.obligation_id FROM compliance_statuses cs
                JOIN entities e ON cs.entity_id = e.id
                WHERE e.org_id = :org_id
            )
        """

    sql += " ORDER BY distance LIMIT :limit"

    params = {"embedding": embedding_str, "limit": limit}
    if entity_id:
        params["entity_id"] = str(entity_id)
    if org_id and not entity_id:
        params["org_id"] = str(org_id)

    result = await db.execute(text(sql), params)
    rows = result.all()

    # Fetch full obligation + regulation objects
    results = []
    for row in rows:
        obl = await db.get(Obligation, row[0])
        if obl:
            reg = await db.get(Regulation, obl.regulation_id)
            if reg:
                results.append((obl, reg, float(row[1])))

    return results


async def _keyword_search(
    db: AsyncSession,
    query: str,
    limit: int,
    entity_id: uuid.UUID | None,
    org_id: uuid.UUID | None,
) -> list[tuple[Obligation, Regulation, float]]:
    """Enhanced keyword search with entity scoping as fallback for vector search."""
    from sqlalchemy import or_, func

    keywords = [w.lower().strip() for w in query.split() if len(w) > 3]
    if not keywords:
        # Return top obligations by severity if no keywords
        q = (
            select(Obligation, Regulation)
            .join(Regulation, Obligation.regulation_id == Regulation.id)
            .order_by(Obligation.severity.desc())
            .limit(limit)
        )
        result = await db.execute(q)
        return [(obl, reg, 1.0) for obl, reg in result.all()]

    # Build search conditions
    conditions = []
    for kw in keywords[:6]:
        conditions.extend([
            Obligation.title.ilike(f"%{kw}%"),
            Obligation.description.ilike(f"%{kw}%"),
            Regulation.title.ilike(f"%{kw}%"),
        ])

    q = (
        select(Obligation, Regulation)
        .join(Regulation, Obligation.regulation_id == Regulation.id)
        .where(or_(*conditions))
    )

    # Scope to entity if provided
    if entity_id:
        q = q.where(
            Obligation.id.in_(
                select(ComplianceStatus.obligation_id)
                .where(ComplianceStatus.entity_id == entity_id)
            )
        )
    elif org_id:
        q = q.where(
            Obligation.id.in_(
                select(ComplianceStatus.obligation_id)
                .join(Entity, ComplianceStatus.entity_id == Entity.id)
                .where(Entity.org_id == org_id)
            )
        )

    q = q.order_by(Obligation.severity.desc()).limit(limit)
    result = await db.execute(q)

    return [(obl, reg, 0.5) for obl, reg in result.all()]
