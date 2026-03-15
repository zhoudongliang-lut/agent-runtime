"""SkillPermissionPolicy — controls what tools each skill type can access."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

# Default allowed tool patterns per skill type
SKILL_TYPE_POLICIES: dict[str, set[str]] = {
    "tool": {"*"},  # Tools skills can use any tool
    "code_exec": {"Bash", "computer", "Read", "Write", "Edit"},
    "rag": {"Read", "Grep", "Glob", "WebFetch", "WebSearch"},
    "composite": {"*"},
}


class SkillPermissionPolicy:
    """Checks whether a skill is allowed to use a specific tool."""

    def __init__(self, overrides: dict[str, set[str]] | None = None):
        self._policies = {**SKILL_TYPE_POLICIES}
        if overrides:
            self._policies.update(overrides)

    def is_allowed(self, skill_type: str, tool_name: str) -> bool:
        allowed = self._policies.get(skill_type, set())
        if "*" in allowed:
            return True
        return tool_name in allowed
