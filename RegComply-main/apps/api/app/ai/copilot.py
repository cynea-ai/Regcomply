"""RAG-powered compliance copilot using Claude with pgvector similarity search."""
import json
import uuid
from typing import AsyncGenerator
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.obligation import Obligation
from app.models.regulation import Regulation
from app.models.entity import Entity
from app.models.copilot import CopilotMessage
from app.ai.embeddings import vector_search

settings = get_settings()

SYSTEM_PROMPT = """You are RegComply's AI Compliance Copilot — an expert assistant for regulatory compliance.
You help legal professionals understand their regulatory obligations across US, UK, and EU jurisdictions.

INSTRUCTIONS:
- Always cite the specific regulation and article/section number when referencing obligations.
- If you are uncertain about something, say so clearly.
- Never give legal advice — provide regulatory information only.
- Respond in clear, professional language suitable for lawyers.
- Use markdown formatting: headings, bullet points, and bold for key terms.
- When referencing obligations from the database, use their exact titles.
- If the context doesn't contain relevant information, acknowledge this and provide general guidance.

{entity_context}

RELEVANT OBLIGATIONS FROM THE DATABASE:
{obligation_context}"""

SUGGESTED_PROMPTS = [
    "What are our outstanding DORA obligations?",
    "Summarise our compliance status for the board",
    "What GDPR requirements apply to our data processing?",
    "Which obligations have upcoming deadlines?",
    "What are the key BSA/AML reporting requirements?",
    "Explain the EU AI Act high-risk system obligations",
    "What MiCA requirements apply to crypto-asset service providers?",
    "Compare GDPR and UK Data Protection Act requirements",
]


async def stream_copilot_response(
    db: AsyncSession,
    conversation_id: uuid.UUID,
    question: str,
    org_id: uuid.UUID,
    user_id: uuid.UUID,
    entity_id: uuid.UUID | None = None,
) -> AsyncGenerator[dict, None]:
    """RAG copilot: vector search → build context → stream Claude response."""

    # 1. Find relevant obligations via vector/keyword search (entity-scoped)
    search_results = await vector_search(
        db, question, limit=8, entity_id=entity_id, org_id=org_id,
    )

    # 2. Build context from search results
    context_parts = []
    sources = []
    for obl, reg, score in search_results:
        context_parts.append(
            f"[{reg.jurisdiction}] **{obl.title}** — {reg.title}\n"
            f"  Type: {obl.obligation_type} | Severity: {obl.severity}\n"
            f"  {obl.description}\n"
            f"  Section: {obl.source_section or 'N/A'}"
            + (f" | Addressee: {obl.addressee}" if obl.addressee else "")
            + (f" | Deadline: {obl.deadline_rule}" if obl.deadline_rule else "")
        )
        sources.append({
            "obligation_id": str(obl.id),
            "obligation_title": obl.title,
            "regulation_title": reg.title,
            "regulation_id": str(reg.id),
            "jurisdiction": reg.jurisdiction,
            "severity": obl.severity,
        })

    obligation_context = "\n\n".join(context_parts) if context_parts else "No specific obligations found matching the query."

    # 3. Build entity context if scoped
    entity_context = ""
    if entity_id:
        entity = await db.get(Entity, entity_id)
        if entity:
            entity_context = (
                f"ENTITY CONTEXT: You are answering questions about {entity.name} "
                f"({entity.entity_type}), operating in jurisdictions: {', '.join(entity.jurisdictions)}, "
                f"sectors: {', '.join(entity.sectors)}. "
                f"Focus your answers on obligations relevant to this entity."
            )

    # 4. Get conversation history
    history_result = await db.execute(
        select(CopilotMessage)
        .where(CopilotMessage.conversation_id == conversation_id)
        .order_by(CopilotMessage.created_at)
    )
    history = history_result.scalars().all()

    messages = []
    for msg in history[-10:]:
        messages.append({"role": msg.role, "content": msg.content})
    messages.append({"role": "user", "content": question})

    system = SYSTEM_PROMPT.format(
        entity_context=entity_context,
        obligation_context=obligation_context,
    )

    # 5. Stream response
    if not settings.ANTHROPIC_API_KEY:
        async for event in _demo_stream(db, conversation_id, question, context_parts, sources):
            yield event
        return

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

        full_content = ""
        with client.messages.stream(
            model="claude-sonnet-4-20250514",
            max_tokens=2048,
            system=system,
            messages=messages,
        ) as stream:
            for text_chunk in stream.text_stream:
                full_content += text_chunk
                yield {"event": "message", "data": json.dumps({"content": text_chunk})}

        # Save assistant message
        assistant_msg = CopilotMessage(
            conversation_id=conversation_id,
            role="assistant",
            content=full_content,
            sources=sources,
        )
        db.add(assistant_msg)
        await db.commit()

        yield {"event": "sources", "data": json.dumps(sources)}
        yield {"event": "done", "data": ""}

    except Exception as e:
        yield {"event": "error", "data": json.dumps({"error": str(e)})}


async def _demo_stream(
    db: AsyncSession,
    conversation_id: uuid.UUID,
    question: str,
    context_parts: list[str],
    sources: list[dict],
) -> AsyncGenerator[dict, None]:
    """Demo streaming without API key."""
    if context_parts:
        response = (
            f"Based on the regulatory obligations in your compliance database, "
            f"here's what I found relevant to your question:\n\n"
        )
        for part in context_parts[:4]:
            response += f"{part}\n\n"
        response += (
            "\n---\n*This is a demo response. Connect your Anthropic API key "
            "for full AI-powered compliance analysis.*"
        )
    else:
        response = (
            "I wasn't able to find specific obligations matching your question in the database. "
            "This could mean:\n\n"
            "- The relevant regulations haven't been ingested yet\n"
            "- Try rephrasing with specific regulation names (e.g., GDPR, DORA, Dodd-Frank)\n\n"
            "---\n*Connect your Anthropic API key for full AI analysis.*"
        )

    # Simulate streaming
    words = response.split(" ")
    for i in range(0, len(words), 3):
        chunk = " ".join(words[i:i+3]) + " "
        yield {"event": "message", "data": json.dumps({"content": chunk})}

    # Save
    assistant_msg = CopilotMessage(
        conversation_id=conversation_id,
        role="assistant",
        content=response,
        sources=sources,
    )
    db.add(assistant_msg)
    await db.commit()

    yield {"event": "sources", "data": json.dumps(sources)}
    yield {"event": "done", "data": ""}
