"""AuditLogger — records all tool calls to the database."""

from __future__ import annotations

import json
import logging
from typing import Any

from sqlalchemy import select

from agent_runtime.models.db import get_session_factory
from agent_runtime.models.tables import AuditLogRow

logger = logging.getLogger(__name__)


class AuditLogger:
    async def log_tool_call(
        self,
        session_id: str,
        tool_name: str,
        detail: dict[str, Any] | None = None,
        blocked: bool = False,
    ) -> None:
        try:
            async with get_session_factory()() as db:
                entry = AuditLogRow(
                    session_id=session_id,
                    event_type="tool_use",
                    tool_name=tool_name,
                    detail_json=json.dumps(detail or {}),
                    blocked=blocked,
                )
                db.add(entry)
                await db.commit()
        except Exception:
            logger.exception("Failed to write audit log")

    async def log_event(
        self,
        session_id: str,
        event_type: str,
        detail: dict[str, Any] | None = None,
    ) -> None:
        try:
            async with get_session_factory()() as db:
                entry = AuditLogRow(
                    session_id=session_id,
                    event_type=event_type,
                    detail_json=json.dumps(detail or {}),
                )
                db.add(entry)
                await db.commit()
        except Exception:
            logger.exception("Failed to write audit log")

    async def query_logs(
        self,
        session_id: str | None = None,
        event_type: str | None = None,
        limit: int = 100,
    ) -> list[AuditLogRow]:
        async with get_session_factory()() as db:
            stmt = select(AuditLogRow).order_by(AuditLogRow.created_at.desc())
            if session_id:
                stmt = stmt.where(AuditLogRow.session_id == session_id)
            if event_type:
                stmt = stmt.where(AuditLogRow.event_type == event_type)
            stmt = stmt.limit(limit)
            result = await db.execute(stmt)
            return list(result.scalars().all())
