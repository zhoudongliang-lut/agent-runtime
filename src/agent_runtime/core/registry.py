"""SkillRegistry — skill discovery, registration, and lifecycle management."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from sqlalchemy import select

from agent_runtime.config import settings
from agent_runtime.core.loader import LoadedSkill, SkillLoader
from agent_runtime.core.skill_package import SkillPackage
from agent_runtime.models.db import get_session_factory
from agent_runtime.models.tables import SkillRow

logger = logging.getLogger(__name__)


class SkillRegistry:
    def __init__(self) -> None:
        self._loader = SkillLoader()
        self._loaded: dict[str, LoadedSkill] = {}  # name → LoadedSkill
        self._packages: dict[str, SkillPackage] = {}  # name → SkillPackage

    async def scan_and_register(self) -> list[str]:
        """Scan skills directory and register new skills in DB."""
        skills_dir = settings.skills_dir
        if not skills_dir.exists():
            logger.warning("Skills directory %s does not exist", skills_dir)
            return []

        registered = []
        for child in sorted(skills_dir.iterdir()):
            if not child.is_dir():
                continue
            manifest = child / "skill.yaml"
            if not manifest.exists():
                continue

            try:
                pkg = SkillPackage.from_directory(child)
                self._packages[pkg.name] = pkg
                await self._upsert_skill_row(pkg)
                registered.append(pkg.name)
                logger.info("Registered skill: %s (%s)", pkg.name, pkg.mode)
            except Exception:
                logger.exception("Failed to register skill from %s", child)

        return registered

    async def enable(self, name: str) -> None:
        """Enable a skill: load it and mark as enabled in DB."""
        pkg = self._packages.get(name)
        if pkg is None:
            raise KeyError(f"Skill '{name}' not registered")

        if name not in self._loaded:
            loaded = await self._loader.load(pkg)
            self._loaded[name] = loaded

        async with get_session_factory()() as db:
            row = await db.get(SkillRow, name)
            if row:
                row.enabled = True
                await db.commit()

        logger.info("Enabled skill: %s", name)

    async def disable(self, name: str) -> None:
        """Disable a skill: unload it and mark as disabled in DB."""
        loaded = self._loaded.pop(name, None)
        if loaded:
            await self._loader.unload(loaded)

        async with get_session_factory()() as db:
            row = await db.get(SkillRow, name)
            if row:
                row.enabled = False
                await db.commit()

        logger.info("Disabled skill: %s", name)

    def get_loaded(self, name: str) -> LoadedSkill | None:
        return self._loaded.get(name)

    def list_all(self) -> list[SkillPackage]:
        return list(self._packages.values())

    def list_enabled(self) -> list[str]:
        return list(self._loaded.keys())

    def get_mcp_servers(self, skill_names: list[str] | None = None) -> dict:
        """Build MCP servers dict for Claude SDK.

        All skills (builtin and external) are exposed as stdio MCP servers.
        If skill_names is provided, only include those skills.
        """
        servers = {}
        for name, loaded in self._loaded.items():
            if skill_names is not None and name not in skill_names:
                continue
            servers[name] = loaded.mcp_config
        return servers

    async def _upsert_skill_row(self, pkg: SkillPackage) -> None:
        async with get_session_factory()() as db:
            row = await db.get(SkillRow, pkg.name)
            if row is None:
                row = SkillRow(
                    name=pkg.name,
                    version=pkg.version,
                    description=pkg.description,
                    skill_type=pkg.skill_type,
                    mode=pkg.mode,
                    config_json=json.dumps(
                        {"tools": pkg.tools, "permissions": pkg.required_permissions}
                    ),
                )
                db.add(row)
            else:
                row.version = pkg.version
                row.description = pkg.description
                row.skill_type = pkg.skill_type
                row.mode = pkg.mode
            await db.commit()

    async def auto_enable_from_db(self) -> None:
        """Re-enable skills that were previously enabled (persisted state)."""
        async with get_session_factory()() as db:
            result = await db.execute(
                select(SkillRow).where(SkillRow.enabled.is_(True))
            )
            for row in result.scalars():
                if row.name in self._packages:
                    try:
                        await self.enable(row.name)
                    except Exception:
                        logger.exception("Failed to re-enable skill %s", row.name)
