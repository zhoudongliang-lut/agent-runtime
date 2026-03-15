"""System endpoints: /api/health, /api/config."""

from __future__ import annotations

from fastapi import APIRouter

from agent_runtime import __version__
from agent_runtime.deps import get_engine, get_registry, get_session_store
from agent_runtime.models.schemas import HealthResponse

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse)
async def health():
    registry = get_registry()
    store = get_session_store()
    return HealthResponse(
        status="ok",
        version=__version__,
        skills_loaded=len(registry.list_enabled()),
        active_sessions=store.active_count(),
    )
