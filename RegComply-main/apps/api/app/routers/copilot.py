"""Copilot router: conversations, messages (SSE streaming), suggested prompts, usage stats."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models.user import User
from app.models.entity import Entity
from app.models.copilot import CopilotConversation, CopilotMessage
from app.schemas.copilot import ConversationCreate, ConversationResponse, MessageCreate, MessageResponse
from app.ai.copilot import stream_copilot_response, SUGGESTED_PROMPTS

router = APIRouter(prefix="/api/copilot", tags=["copilot"])


@router.get("/conversations", response_model=list[ConversationResponse])
async def list_conversations(
    entity_id: UUID | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(CopilotConversation)
        .where(CopilotConversation.org_id == user.org_id)
    )
    if entity_id:
        query = query.where(CopilotConversation.entity_id == entity_id)

    result = await db.execute(query.order_by(CopilotConversation.created_at.desc()))
    conversations = result.scalars().all()

    items = []
    for conv in conversations:
        last_msg = None
        if conv.messages:
            last_msg = conv.messages[-1].content[:100] if conv.messages else None
        items.append(ConversationResponse(
            id=conv.id, org_id=conv.org_id, user_id=conv.user_id,
            entity_id=conv.entity_id, title=conv.title,
            created_at=conv.created_at, last_message=last_msg,
        ))
    return items


@router.post("/conversations", response_model=ConversationResponse, status_code=201)
async def create_conversation(
    req: ConversationCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Validate entity belongs to org if provided
    if req.entity_id:
        entity = await db.get(Entity, req.entity_id)
        if not entity or entity.org_id != user.org_id:
            raise HTTPException(status_code=400, detail="Invalid entity")

    conv = CopilotConversation(
        org_id=user.org_id,
        user_id=user.id,
        entity_id=req.entity_id,
        title=req.title or "New conversation",
    )
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return ConversationResponse(
        id=conv.id, org_id=conv.org_id, user_id=conv.user_id,
        entity_id=conv.entity_id, title=conv.title, created_at=conv.created_at,
    )


@router.delete("/conversations/{conv_id}", status_code=204)
async def delete_conversation(
    conv_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conv = await db.get(CopilotConversation, conv_id)
    if not conv or conv.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Conversation not found")
    await db.delete(conv)
    await db.commit()


@router.get("/conversations/{conv_id}/messages", response_model=list[MessageResponse])
async def get_messages(
    conv_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conv = await db.get(CopilotConversation, conv_id)
    if not conv or conv.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Conversation not found")

    result = await db.execute(
        select(CopilotMessage)
        .where(CopilotMessage.conversation_id == conv_id)
        .order_by(CopilotMessage.created_at)
    )
    return result.scalars().all()


@router.post("/conversations/{conv_id}/messages")
async def send_message(
    conv_id: UUID,
    req: MessageCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conv = await db.get(CopilotConversation, conv_id)
    if not conv or conv.org_id != user.org_id:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Save user message
    user_msg = CopilotMessage(
        conversation_id=conv_id, role="user", content=req.content, sources=[]
    )
    db.add(user_msg)
    await db.commit()

    # Update conversation title from first message
    if not conv.title or conv.title == "New conversation":
        conv.title = req.content[:80]
        await db.commit()

    return EventSourceResponse(
        stream_copilot_response(
            db, conv_id, req.content, user.org_id, user.id, conv.entity_id,
        )
    )


# ── Suggested prompts ─────────────────────────────────────────────────────


@router.get("/suggested-prompts")
async def get_suggested_prompts(
    entity_id: UUID | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get suggested prompts, optionally scoped to an entity."""
    prompts = list(SUGGESTED_PROMPTS)

    if entity_id:
        entity = await db.get(Entity, entity_id)
        if entity:
            name = entity.name
            prompts = [
                f"What obligations apply to {name}?",
                f"What is {name}'s current compliance status?",
                f"Which {', '.join(entity.jurisdictions)} regulations affect {name}?",
                f"What are the upcoming deadlines for {name}?",
                f"Summarise the compliance risks for {name}",
            ] + prompts[:3]

    return {"prompts": prompts}


# ── Usage analytics ───────────────────────────────────────────────────────


@router.get("/usage")
async def get_copilot_usage(
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get copilot usage statistics for the organization."""
    # Total conversations
    conv_count = await db.execute(
        select(func.count(CopilotConversation.id))
        .where(CopilotConversation.org_id == user.org_id)
    )

    # Total messages
    msg_count = await db.execute(
        select(func.count(CopilotMessage.id))
        .join(CopilotConversation, CopilotMessage.conversation_id == CopilotConversation.id)
        .where(CopilotConversation.org_id == user.org_id)
    )

    # User queries (user role messages)
    query_count = await db.execute(
        select(func.count(CopilotMessage.id))
        .join(CopilotConversation, CopilotMessage.conversation_id == CopilotConversation.id)
        .where(
            CopilotConversation.org_id == user.org_id,
            CopilotMessage.role == "user",
        )
    )

    # Queries by user
    by_user = await db.execute(
        select(User.name, func.count(CopilotMessage.id).label("count"))
        .join(CopilotConversation, CopilotMessage.conversation_id == CopilotConversation.id)
        .join(User, CopilotConversation.user_id == User.id)
        .where(
            CopilotConversation.org_id == user.org_id,
            CopilotMessage.role == "user",
        )
        .group_by(User.name)
        .order_by(func.count(CopilotMessage.id).desc())
    )

    return {
        "total_conversations": conv_count.scalar() or 0,
        "total_messages": msg_count.scalar() or 0,
        "total_queries": query_count.scalar() or 0,
        "queries_by_user": [{"name": r[0], "count": r[1]} for r in by_user.all()],
    }


# ── Embed obligations (admin) ────────────────────────────────────────────


@router.post("/embed")
async def embed_obligations(
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Embed all obligations for vector search (requires OpenAI API key)."""
    from app.ai.embeddings import embed_all_obligations
    count = await embed_all_obligations(db)
    return {"embedded": count, "message": f"Embedded {count} obligations"}
