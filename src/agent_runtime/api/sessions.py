"""Session and query endpoints."""

from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException
from sse_starlette.sse import EventSourceResponse

from agent_runtime.deps import get_engine, get_session_store
from agent_runtime.models.schemas import (
    CreateSessionRequest,
    HistoryResponse,
    QueryRequest,
    SessionInfo,
    SessionListResponse,
    TurnInfo,
)

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=SessionInfo)
async def create_session(req: CreateSessionRequest):
    engine = get_engine()
    session_id = await engine.create_session(
        system_prompt=req.system_prompt,
        skills=req.skills,
        max_turns=req.max_turns,
    )
    store = get_session_store()
    session = await store.get(session_id)
    return SessionInfo(
        id=session.id,
        system_prompt=session.system_prompt,
        skills=json.loads(session.skills_json),
        max_turns=session.max_turns,
        status=session.status,
        created_at=session.created_at,
    )


@router.get("", response_model=SessionListResponse)
async def list_sessions():
    store = get_session_store()
    rows = await store.list_sessions()
    sessions = [
        SessionInfo(
            id=r.id,
            system_prompt=r.system_prompt,
            skills=json.loads(r.skills_json),
            max_turns=r.max_turns,
            status=r.status,
            created_at=r.created_at,
        )
        for r in rows
    ]
    return SessionListResponse(sessions=sessions)


@router.post("/{session_id}/query")
async def query_session(session_id: str, req: QueryRequest):
    engine = get_engine()

    async def event_stream():
        async for event in engine.query(session_id, req.prompt):
            event_type = event.pop("type", "message")
            yield {"event": event_type, "data": json.dumps(event)}

    return EventSourceResponse(event_stream())


@router.get("/{session_id}/history", response_model=HistoryResponse)
async def get_history(session_id: str):
    store = get_session_store()
    session = await store.get(session_id)
    if session is None:
        raise HTTPException(404, "Session not found")

    turns = await store.get_history(session_id)
    return HistoryResponse(
        session_id=session_id,
        turns=[
            TurnInfo(
                role=t.role,
                content=t.content,
                tool_calls=json.loads(t.tool_calls_json),
                created_at=t.created_at,
            )
            for t in turns
        ],
    )


@router.delete("/{session_id}")
async def close_session(session_id: str):
    engine = get_engine()
    await engine.close_session(session_id)
    return {"status": "closed", "session_id": session_id}
