"""Pipeline orchestrator: ingestion → change detection → extraction → alerting."""
import hashlib
from datetime import datetime, timezone
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.regulation import Regulation
from app.models.obligation import Obligation
from app.models.regulatory_change import RegulatoryChange
from app.models.alert import Alert
from app.models.entity import Entity
from app.models.pipeline_run import PipelineRun
from app.ai.extractor import extract_obligations


SourceType = Literal["federal_register", "legislation_uk", "eurlex", "manual"]


def _text_hash(text: str) -> str:
    """Generate SHA-256 hash of regulation text for change detection."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


async def run_pipeline(
    db: AsyncSession,
    source: SourceType = "federal_register",
    extract: bool = True,
) -> PipelineRun:
    """Run the full ingestion pipeline for a given source."""
    run = PipelineRun(
        source=source,
        status="running",
        started_at=datetime.now(timezone.utc),
    )
    db.add(run)
    await db.flush()

    log_lines: list[str] = []
    errors: list[str] = []

    try:
        # 1. Fetch regulations from source
        log_lines.append(f"[{source}] Fetching regulations...")
        raw_regulations = await _fetch_from_source(source)
        run.regulations_fetched = len(raw_regulations)
        log_lines.append(f"[{source}] Fetched {len(raw_regulations)} regulations")

        # 2. Upsert regulations + detect changes
        new_count = 0
        updated_count = 0
        changes_count = 0

        for raw in raw_regulations:
            reg, is_new, has_changed = await _upsert_regulation(db, raw)

            if is_new:
                new_count += 1
                log_lines.append(f"  NEW: {reg.title[:80]}")
            elif has_changed:
                updated_count += 1
                changes_count += 1
                log_lines.append(f"  UPDATED: {reg.title[:80]}")

            # 3. Extract obligations from new/changed regulations
            if extract and (is_new or has_changed) and reg.full_text:
                log_lines.append(f"  Extracting obligations from: {reg.title[:60]}...")
                try:
                    extracted = await extract_obligations(reg.full_text, reg.title)
                    obl_count = await _store_obligations(db, reg.id, extracted)
                    run.obligations_extracted += obl_count
                    log_lines.append(f"  Extracted {obl_count} obligations")
                except Exception as e:
                    errors.append(f"Extraction error for {reg.title}: {str(e)}")

        run.regulations_new = new_count
        run.regulations_updated = updated_count
        run.changes_detected = changes_count

        await db.flush()
        log_lines.append(f"\nPipeline complete: {new_count} new, {updated_count} updated, "
                         f"{run.obligations_extracted} obligations extracted")

        run.status = "completed"

    except Exception as e:
        run.status = "failed"
        errors.append(str(e))
        log_lines.append(f"PIPELINE FAILED: {e}")

    run.errors = errors
    run.log = "\n".join(log_lines)
    run.completed_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(run)

    return run


async def _fetch_from_source(source: SourceType) -> list[dict]:
    """Fetch raw regulation data from the specified source."""
    if source == "federal_register":
        from app.pipeline.sources.federal_register import fetch_recent_rules
        return await fetch_recent_rules()
    elif source == "legislation_uk":
        from app.pipeline.sources.legislation_uk import fetch_recent_legislation
        return await fetch_recent_legislation()
    elif source == "eurlex":
        from app.pipeline.sources.eurlex import fetch_recent_eu_legislation
        return await fetch_recent_eu_legislation()
    else:
        return []


async def _upsert_regulation(
    db: AsyncSession, raw: dict
) -> tuple[Regulation, bool, bool]:
    """Insert or update a regulation. Returns (regulation, is_new, has_changed)."""
    # Try to find existing by reference number + jurisdiction
    ref = raw.get("reference_number", "")
    jurisdiction = raw.get("jurisdiction", "")

    existing = None
    if ref:
        result = await db.execute(
            select(Regulation).where(
                Regulation.reference_number == ref,
                Regulation.jurisdiction == jurisdiction,
            )
        )
        existing = result.scalar_one_or_none()

    if not existing and raw.get("title"):
        result = await db.execute(
            select(Regulation).where(
                Regulation.title == raw["title"],
                Regulation.jurisdiction == jurisdiction,
            )
        )
        existing = result.scalar_one_or_none()

    full_text = raw.get("full_text", "")
    new_hash = _text_hash(full_text) if full_text else None

    if existing:
        # Check for changes
        has_changed = False
        if new_hash and existing.text_hash and new_hash != existing.text_hash:
            has_changed = True
            # Create change event
            change = RegulatoryChange(
                regulation_id=existing.id,
                change_type="amended",
                summary=f"Text change detected in {existing.title}. Hash changed from {existing.text_hash[:12]}... to {new_hash[:12]}...",
                impact_level=_assess_impact(existing, full_text),
                previous_text_hash=existing.text_hash,
                detected_at=datetime.now(timezone.utc),
            )
            db.add(change)

            existing.full_text = full_text
            existing.text_hash = new_hash

        # Update metadata even if text hasn't changed
        if raw.get("summary") and not existing.summary:
            existing.summary = raw["summary"]

        return existing, False, has_changed

    else:
        # New regulation
        from datetime import date as date_type
        eff_date = raw.get("effective_date")
        if isinstance(eff_date, str) and eff_date:
            try:
                eff_date = date_type.fromisoformat(eff_date[:10])
            except ValueError:
                eff_date = None

        reg = Regulation(
            jurisdiction=jurisdiction,
            source=raw.get("source_agency", raw.get("source", "")),
            title=raw.get("title", ""),
            reference_number=ref or None,
            url=raw.get("url"),
            effective_date=eff_date,
            status="active",
            sectors=raw.get("sectors", []),
            summary=raw.get("summary"),
            full_text=full_text or None,
            text_hash=new_hash,
        )
        db.add(reg)
        await db.flush()

        return reg, True, False


async def _store_obligations(
    db: AsyncSession, regulation_id, extracted: list[dict]
) -> int:
    """Store extracted obligations, avoiding duplicates."""
    # Get existing obligation titles for this regulation
    result = await db.execute(
        select(Obligation.title).where(Obligation.regulation_id == regulation_id)
    )
    existing_titles = {row[0].lower() for row in result}

    count = 0
    for obl_data in extracted:
        title = obl_data.get("title", "")
        if not title or title.lower() in existing_titles:
            continue

        obl = Obligation(
            regulation_id=regulation_id,
            title=title,
            description=obl_data.get("description", ""),
            obligation_type=obl_data.get("obligation_type", "other"),
            addressee=obl_data.get("addressee"),
            severity=obl_data.get("severity", "medium"),
            frequency=obl_data.get("frequency"),
            deadline_rule=obl_data.get("deadline_rule"),
            applicable_sectors=obl_data.get("applicable_sectors", []),
            applicable_entity_types=obl_data.get("applicable_entity_types", []),
            source_section=obl_data.get("source_section"),
            extraction_confidence=obl_data.get("confidence"),
        )
        db.add(obl)
        existing_titles.add(title.lower())
        count += 1

    await db.flush()
    return count


def _assess_impact(regulation: Regulation, new_text: str) -> str:
    """Assess impact level of a regulation change."""
    # Simple heuristic based on text length change
    old_len = len(regulation.full_text) if regulation.full_text else 0
    new_len = len(new_text) if new_text else 0

    if old_len == 0:
        return "medium"

    change_ratio = abs(new_len - old_len) / old_len
    if change_ratio > 0.3:
        return "high"
    elif change_ratio > 0.1:
        return "medium"
    return "low"


async def ingest_manual_regulation(
    db: AsyncSession,
    title: str,
    text: str,
    jurisdiction: str,
    source: str = "Manual Upload",
    sectors: list[str] | None = None,
    extract: bool = True,
) -> tuple[Regulation, int]:
    """Manually ingest a regulation and optionally extract obligations."""
    text_hash = _text_hash(text)

    reg = Regulation(
        jurisdiction=jurisdiction,
        source=source,
        title=title,
        status="active",
        sectors=sectors or [],
        full_text=text,
        text_hash=text_hash,
    )
    db.add(reg)
    await db.flush()

    obl_count = 0
    if extract and text:
        extracted = await extract_obligations(text, title)
        obl_count = await _store_obligations(db, reg.id, extracted)

    await db.commit()
    await db.refresh(reg)

    return reg, obl_count
