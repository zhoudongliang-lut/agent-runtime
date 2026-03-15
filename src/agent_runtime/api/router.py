"""Top-level API router."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from agent_runtime.api.auth import verify_token
from agent_runtime.api.sessions import router as sessions_router
from agent_runtime.api.skills import router as skills_router
from agent_runtime.api.system import router as system_router
from agent_runtime.api.audit_api import router as audit_router

api_router = APIRouter(prefix="/api", dependencies=[Depends(verify_token)])
api_router.include_router(system_router)
api_router.include_router(skills_router)
api_router.include_router(sessions_router)
api_router.include_router(audit_router)
