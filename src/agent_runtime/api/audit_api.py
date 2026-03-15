"""Audit log query endpoint."""

from __future__ import annotations

import json

from fastapi import APIRouter, Query

from agent_runtime.deps import get_audit_logger
from agent_runtime.models.schemas import AuditEntry, AuditListResponse

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", response_model=AuditListResponse)
async def list_audit_logs(
    session_id: str | None = Query(None),
    event_type: str | None = Query(None),
    limit: int = Query(100, le=1000),
):
    audit = get_audit_logger()
    rows = await audit.query_logs(
        session_id=session_id, event_type=event_type, limit=limit
    )
    entries = [
        AuditEntry(
            id=r.id,
            session_id=r.session_id,
            event_type=r.event_type,
            tool_name=r.tool_name,
            detail=json.loads(r.detail_json),
            blocked=r.blocked,
            created_at=r.created_at,
        )
        for r in rows
    ]
    return AuditListResponse(entries=entries)
