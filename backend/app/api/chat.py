"""Chat/RAG API endpoints with streaming support."""
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.chat import ChatSession, ChatMessage
from app.models.dataset import Dataset
from app.models.user import WorkspaceMember
from app.services.query_engine import QueryEngine
from app.api.settings import get_user_settings
import json

router = APIRouter()


class ChatRequest(BaseModel):
    workspace_id: str
    dataset_id: str | None = None
    message: str
    session_id: str | None = None
    stream: bool = True


class ChatMessageResponse(BaseModel):
    role: str
    content: str
    sources: list = []


async def verify_workspace_access(db: AsyncSession, user_id: str, workspace_id: str):
    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == uuid.UUID(workspace_id),
            WorkspaceMember.user_id == uuid.UUID(user_id),
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Access denied")


@router.post("/")
async def chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Send a message and get RAG response. Supports streaming."""
    await verify_workspace_access(db, current_user["sub"], request.workspace_id)

    # Get or create session
    session = None
    if request.session_id:
        result = await db.execute(
            select(ChatSession).where(
                ChatSession.id == uuid.UUID(request.session_id),
                ChatSession.workspace_id == uuid.UUID(request.workspace_id),
            )
        )
        session = result.scalar_one_or_none()

    if not session:
        session = ChatSession(
            workspace_id=uuid.UUID(request.workspace_id),
            dataset_id=uuid.UUID(request.dataset_id) if request.dataset_id else None,
            title=request.message[:50] + ("..." if len(request.message) > 50 else ""),
        )
        db.add(session)
        await db.flush()

    # Save user message
    user_msg = ChatMessage(
        session_id=session.id,
        role="user",
        content=request.message,
    )
    db.add(user_msg)
    await db.commit()

    # Get user settings for LLM
    user_settings = await get_user_settings(db, current_user["sub"])

    # Get RAG response
    query_engine = QueryEngine(
        llm_provider=user_settings.get("default_llm_provider"),
        llm_model=user_settings.get("default_llm_model"),
        openai_key=user_settings.get("openai_api_key"),
        anthropic_key=user_settings.get("anthropic_api_key"),
    )
    if request.stream:
        async def generate():
            full_content = []
            sources = []
            async for chunk in query_engine.query_stream(
                query=request.message,
                dataset_id=request.dataset_id,
                workspace_id=request.workspace_id,
            ):
                if chunk.get("type") == "content":
                    full_content.append(chunk.get("content", ""))
                    yield f"data: {json.dumps(chunk)}\n\n"
                elif chunk.get("type") == "sources":
                    sources = chunk.get("sources", [])

            # Save assistant message (need new session for async)
            from app.core.database import AsyncSessionLocal
            async with AsyncSessionLocal() as async_db:
                assistant_msg = ChatMessage(
                    session_id=session.id,
                    role="assistant",
                    content="".join(full_content),
                    sources=sources,
                )
                async_db.add(assistant_msg)
                await async_db.commit()
            yield f"data: {json.dumps({'type': 'session', 'session_id': str(session.id)})}\n\n"

        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )
    else:
        result = await query_engine.query(
            query=request.message,
            dataset_id=request.dataset_id,
            workspace_id=request.workspace_id,
        )
        return {
            "session_id": str(session.id),
            "message": ChatMessageResponse(
                role="assistant",
                content=result["content"],
                sources=result.get("sources", []),
            ),
        }


@router.get("/sessions")
async def list_sessions(
    workspace_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List chat sessions for workspace."""
    await verify_workspace_access(db, current_user["sub"], workspace_id)

    result = await db.execute(
        select(ChatSession)
        .where(ChatSession.workspace_id == uuid.UUID(workspace_id))
        .order_by(ChatSession.updated_at.desc())
        .limit(50)
    )
    sessions = result.scalars().all()

    return [
        {
            "id": str(s.id),
            "title": s.title,
            "dataset_id": str(s.dataset_id) if s.dataset_id else None,
            "created_at": s.created_at.isoformat() if s.created_at else "",
        }
        for s in sessions
    ]


@router.get("/sessions/{session_id}/messages")
async def get_session_messages(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get messages for a chat session."""
    result = await db.execute(
        select(ChatSession).where(ChatSession.id == uuid.UUID(session_id))
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    await verify_workspace_access(db, current_user["sub"], str(session.workspace_id))

    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.session_id == uuid.UUID(session_id))
        .order_by(ChatMessage.created_at)
    )
    messages = result.scalars().all()

    return [
        {
            "id": str(m.id),
            "role": m.role,
            "content": m.content,
        "sources": m.sources or [],
        "created_at": m.created_at.isoformat() if m.created_at else "",
    }
    for m in messages
]


@router.get("/sessions/{session_id}/export")
async def export_session(
    session_id: str,
    format: str = Query("jsonl", regex="^(jsonl|txt)$"),
    redact: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Export chat transcript (jsonl or txt). If redact=True, hides user messages and sources."""
    result = await db.execute(select(ChatSession).where(ChatSession.id == uuid.UUID(session_id)))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    await verify_workspace_access(db, current_user["sub"], str(session.workspace_id))

    msg_result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.session_id == uuid.UUID(session_id))
        .order_by(ChatMessage.created_at)
    )
    messages = msg_result.scalars().all()

    def maybe_redact(msg: ChatMessage) -> dict:
        content = "[REDACTED]" if (redact and msg.role == "user") else msg.content
        return {
            "id": str(msg.id),
            "role": msg.role,
            "content": content,
            "sources": [] if redact else (msg.sources or []),
            "created_at": msg.created_at.isoformat() if msg.created_at else "",
        }

    if format == "txt":
        def gen_txt():
            for m in messages:
                data = maybe_redact(m)
                yield f"[{data['role']}] {data['content']}\n"
        return StreamingResponse(
            gen_txt(),
            media_type="text/plain",
            headers={"Content-Disposition": f'attachment; filename=\"chat_{session_id}.txt\"'},
        )

    # jsonl
    def gen_jsonl():
        for m in messages:
            yield json.dumps(maybe_redact(m)) + "\n"

    from app.services.audit import log_action
    from app.models.audit import AuditAction
    await log_action(
        db,
        action=AuditAction.EXPORT,
        user_id=current_user["sub"],
        workspace_id=str(session.workspace_id),
        dataset_id=str(session.dataset_id) if session.dataset_id else None,
        target_type="chat_session",
        target_id=session_id,
        detail={"format": format, "redact": redact, "count": len(messages)},
    )

    return StreamingResponse(
        gen_jsonl(),
        media_type="application/x-ndjson",
        headers={"Content-Disposition": f'attachment; filename=\"chat_{session_id}.jsonl\"'},
    )
