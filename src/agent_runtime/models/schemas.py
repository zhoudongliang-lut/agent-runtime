"""Pydantic request/response schemas."""

from __future__ import annotations

import datetime
from typing import Any

from pydantic import BaseModel, Field


# ── Skills ──────────────────────────────────────────────────────


class SkillInfo(BaseModel):
    name: str
    version: str
    description: str
    skill_type: str
    mode: str
    enabled: bool


class SkillListResponse(BaseModel):
    skills: list[SkillInfo]


# ── Sessions ────────────────────────────────────────────────────


class CreateSessionRequest(BaseModel):
    system_prompt: str = ""
    skills: list[str] = Field(default_factory=list)
    max_turns: int = 30


class SessionInfo(BaseModel):
    id: str
    system_prompt: str
    skills: list[str]
    max_turns: int
    status: str
    created_at: datetime.datetime


class SessionListResponse(BaseModel):
    sessions: list[SessionInfo]


class QueryRequest(BaseModel):
    prompt: str


# ── Turns / History ─────────────────────────────────────────────


class TurnInfo(BaseModel):
    role: str
    content: str
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime.datetime


class HistoryResponse(BaseModel):
    session_id: str
    turns: list[TurnInfo]


# ── Audit ───────────────────────────────────────────────────────


class AuditEntry(BaseModel):
    id: int
    session_id: str
    event_type: str
    tool_name: str
    detail: dict[str, Any]
    blocked: bool
    created_at: datetime.datetime


class AuditListResponse(BaseModel):
    entries: list[AuditEntry]


# ── Health ──────────────────────────────────────────────────────


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str
    skills_loaded: int
    active_sessions: int
