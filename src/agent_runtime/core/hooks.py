"""SecurityHookFactory — security hooks for Claude Agent SDK."""

from __future__ import annotations

import logging
import re

from agent_runtime.config import settings

logger = logging.getLogger(__name__)


class BashGuard:
    """Pre-tool-use hook that blocks dangerous bash commands."""

    def __init__(self, blocked_patterns: list[str] | None = None):
        self._blocked = blocked_patterns or settings.bash_blocked_commands
        self._compiled = [re.compile(re.escape(p)) for p in self._blocked]

    def check(self, tool_name: str, tool_input: dict) -> tuple[bool, str]:
        """Returns (allowed, reason). If not allowed, reason explains why."""
        if tool_name not in ("Bash", "bash", "computer"):
            return True, ""

        command = tool_input.get("command", "")
        for pattern, raw in zip(self._compiled, self._blocked):
            if pattern.search(command):
                reason = f"Blocked dangerous command matching: {raw}"
                logger.warning("BashGuard blocked: %s (pattern: %s)", command, raw)
                return False, reason

        return True, ""


class SecurityHookFactory:
    """Creates security hooks for Agent sessions."""

    def __init__(self):
        self.bash_guard = BashGuard()

    def check_tool_use(self, tool_name: str, tool_input: dict) -> tuple[bool, str]:
        return self.bash_guard.check(tool_name, tool_input)
