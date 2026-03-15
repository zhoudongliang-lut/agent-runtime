"""Bash command sandbox validation."""

from __future__ import annotations

import re
import shlex

from agent_runtime.config import settings


def validate_bash_command(command: str) -> tuple[bool, str]:
    """Validate a bash command against blocked patterns.

    Returns (is_safe, reason).
    """
    for blocked in settings.bash_blocked_commands:
        if blocked in command:
            return False, f"Command contains blocked pattern: {blocked}"

    # Block pipe-to-shell patterns
    if re.search(r"\|\s*(ba)?sh\b", command):
        return False, "Piping to shell is not allowed"

    # Block backgrounded reverse shells
    if re.search(r"/dev/tcp/", command):
        return False, "Network device access is not allowed"

    return True, ""
