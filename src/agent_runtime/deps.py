"""FastAPI dependency injection — singleton access to core services."""

from __future__ import annotations

from agent_runtime.core.engine import AgentEngine
from agent_runtime.core.registry import SkillRegistry
from agent_runtime.core.session_store import SessionStore
from agent_runtime.security.audit import AuditLogger

_registry: SkillRegistry | None = None
_session_store: SessionStore | None = None
_audit_logger: AuditLogger | None = None
_engine: AgentEngine | None = None


def init_services() -> None:
    global _registry, _session_store, _audit_logger, _engine
    _registry = SkillRegistry()
    _session_store = SessionStore()
    _audit_logger = AuditLogger()
    _engine = AgentEngine(_registry, _session_store, _audit_logger)


def get_registry() -> SkillRegistry:
    assert _registry is not None
    return _registry


def get_session_store() -> SessionStore:
    assert _session_store is not None
    return _session_store


def get_audit_logger() -> AuditLogger:
    assert _audit_logger is not None
    return _audit_logger


def get_engine() -> AgentEngine:
    assert _engine is not None
    return _engine
