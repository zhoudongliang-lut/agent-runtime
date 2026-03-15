"""SessionStore — session lifecycle and persistence."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import select

from agent_runtime.models.db import get_session_factory
from agent_runtime.models.tables import SessionRow, TurnRow


class SessionStore:
    def __init__(self) -> None:
        self._active: set[str] = set()

    async def create(
        self,
        system_prompt: str = "",
        skills: list[str] | None = None,
        max_turns: int = 30,
    ) -> str:
        session_id = str(uuid.uuid4())
        async with get_session_factory()() as db:
            row = SessionRow(
                id=session_id,
                system_prompt=system_prompt,
                skills_json=json.dumps(skills or []),
                max_turns=max_turns,
                status="active",
            )
            db.add(row)
            await db.commit()
        self._active.add(session_id)
        return session_id

    async def get(self, session_id: str) -> SessionRow | None:
        async with get_session_factory()() as db:
            return await db.get(SessionRow, session_id)

    async def list_sessions(self) -> list[SessionRow]:
        async with get_session_factory()() as db:
            result = await db.execute(
                select(SessionRow).order_by(SessionRow.created_at.desc())
            )
            return list(result.scalars().all())

    async def close(self, session_id: str) -> None:
        self._active.discard(session_id)
        async with get_session_factory()() as db:
            row = await db.get(SessionRow, session_id)
            if row:
                row.status = "closed"
                await db.commit()

    async def add_turn(
        self,
        session_id: str,
        role: str,
        content: str,
        tool_calls: list | None = None,
    ) -> None:
        async with get_session_factory()() as db:
            turn = TurnRow(
                session_id=session_id,
                role=role,
                content=content,
                tool_calls_json=json.dumps(tool_calls or []),
            )
            db.add(turn)
            await db.commit()

    async def get_history(self, session_id: str) -> list[TurnRow]:
        async with get_session_factory()() as db:
            result = await db.execute(
                select(TurnRow)
                .where(TurnRow.session_id == session_id)
                .order_by(TurnRow.created_at)
            )
            return list(result.scalars().all())

    def active_count(self) -> int:
        return len(self._active)
