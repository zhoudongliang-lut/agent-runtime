"""Parse skill.yaml manifest files."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class SkillPackage:
    name: str
    version: str = "0.0.0"
    description: str = ""
    skill_type: str = "tool"  # tool | code_exec | rag | composite
    mode: str = "builtin"  # builtin | external
    # builtin fields
    module: str = ""
    tools: list[str] = field(default_factory=list)
    # external fields
    transport: str = "stdio"
    command: str = ""
    args: list[str] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)
    # common
    required_permissions: list[str] = field(default_factory=list)
    # resolved paths
    directory: Path = field(default_factory=lambda: Path("."))
    skill_md: str = ""

    @classmethod
    def from_directory(cls, path: Path) -> SkillPackage:
        manifest = path / "skill.yaml"
        if not manifest.exists():
            raise FileNotFoundError(f"No skill.yaml in {path}")

        with open(manifest) as f:
            data = yaml.safe_load(f) or {}

        pkg = cls(
            name=data.get("name", path.name),
            version=data.get("version", "0.0.0"),
            description=data.get("description", ""),
            skill_type=data.get("type", "tool"),
            mode=data.get("mode", "builtin"),
            module=data.get("module", ""),
            tools=data.get("tools", []),
            transport=data.get("transport", "stdio"),
            command=data.get("command", ""),
            args=data.get("args", []),
            env=data.get("env", {}),
            required_permissions=data.get("required_permissions", []),
            directory=path,
        )

        skill_md = path / "SKILL.md"
        if skill_md.exists():
            pkg.skill_md = skill_md.read_text()

        return pkg
