"""Skill management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from agent_runtime.deps import get_registry
from agent_runtime.models.schemas import SkillInfo, SkillListResponse

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("", response_model=SkillListResponse)
async def list_skills():
    registry = get_registry()
    enabled_names = set(registry.list_enabled())
    skills = [
        SkillInfo(
            name=pkg.name,
            version=pkg.version,
            description=pkg.description,
            skill_type=pkg.skill_type,
            mode=pkg.mode,
            enabled=pkg.name in enabled_names,
        )
        for pkg in registry.list_all()
    ]
    return SkillListResponse(skills=skills)


@router.post("/scan")
async def scan_skills():
    registry = get_registry()
    registered = await registry.scan_and_register()
    return {"registered": registered}


@router.post("/{name}/enable")
async def enable_skill(name: str):
    registry = get_registry()
    try:
        await registry.enable(name)
    except KeyError:
        raise HTTPException(404, f"Skill '{name}' not found")
    return {"status": "enabled", "name": name}


@router.post("/{name}/disable")
async def disable_skill(name: str):
    registry = get_registry()
    await registry.disable(name)
    return {"status": "disabled", "name": name}
