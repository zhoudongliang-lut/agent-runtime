"""AgentEngine — wraps Claude SDK for session-based agent interactions."""

from __future__ import annotations

import json
import logging
from typing import Any, AsyncIterator

from claude_code_sdk import (
    ClaudeCodeOptions,
    ClaudeSDKError,
    query as claude_query,
    AssistantMessage,
    UserMessage,
    SystemMessage,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
    ToolResultBlock,
)

from agent_runtime.config import settings
from agent_runtime.core.registry import SkillRegistry
from agent_runtime.core.session_store import SessionStore
from agent_runtime.security.audit import AuditLogger

logger = logging.getLogger(__name__)


class AgentEngine:
    def __init__(
        self,
        registry: SkillRegistry,
        session_store: SessionStore,
        audit_logger: AuditLogger,
    ) -> None:
        self._registry = registry
        self._sessions = session_store
        self._audit = audit_logger
        # Track conversation history per session for multi-turn
        self._histories: dict[str, list[str]] = {}
        # Track SDK session IDs for conversation continuation
        self._sdk_sessions: dict[str, str] = {}

    async def create_session(
        self,
        system_prompt: str = "",
        skills: list[str] | None = None,
        max_turns: int = 30,
    ) -> str:
        session_id = await self._sessions.create(
            system_prompt=system_prompt,
            skills=skills,
            max_turns=max_turns,
        )
        self._histories[session_id] = []
        return session_id

    async def query(
        self, session_id: str, prompt: str
    ) -> AsyncIterator[dict[str, Any]]:
        session = await self._sessions.get(session_id)
        if session is None:
            yield {"type": "error", "error": "Session not found"}
            return
        if session.status != "active":
            yield {"type": "error", "error": "Session is closed"}
            return

        # Record user turn
        await self._sessions.add_turn(session_id, "user", prompt)

        # Build system prompt with skill instructions
        system_parts = []
        if session.system_prompt:
            system_parts.append(session.system_prompt)

        enabled_skills = json.loads(session.skills_json)
        for skill_name in enabled_skills:
            loaded = self._registry.get_loaded(skill_name)
            if loaded and loaded.package.skill_md:
                system_parts.append(
                    f"## Skill: {skill_name}\n{loaded.package.skill_md}"
                )

        system_prompt = "\n\n".join(system_parts) if system_parts else None

        # Build MCP servers for enabled skills in this session
        mcp_servers = self._registry.get_mcp_servers(enabled_skills)
        logger.info(
            "Session %s: %d MCP servers: %s",
            session_id[:8],
            len(mcp_servers),
            list(mcp_servers.keys()),
        )

        # Build options
        options = ClaudeCodeOptions(
            system_prompt=system_prompt,
            max_turns=session.max_turns,
            model=settings.model,
            permission_mode=settings.default_permission_mode,
            mcp_servers=mcp_servers if mcp_servers else {},
        )

        # Continue conversation if we have a previous SDK session
        sdk_session_id = self._sdk_sessions.get(session_id)
        if sdk_session_id:
            options.resume = sdk_session_id
            options.continue_conversation = True

        # Collect assistant response text for history
        assistant_text_parts = []
        tool_calls_collected = []

        try:
            async for message in claude_query(prompt=prompt, options=options):
                # Skip non-assistant messages (user echo, system, patched sentinel)
                if not isinstance(
                    message, (AssistantMessage, ResultMessage, UserMessage, SystemMessage)
                ):
                    continue
                if isinstance(message, (UserMessage, SystemMessage)):
                    continue
                try:
                    events = self._process_message(message)
                except Exception:
                    continue
                for event in events:
                    if event["type"] == "text":
                        assistant_text_parts.append(event["text"])
                    elif event["type"] == "tool_use":
                        tool_calls_collected.append(event)
                        await self._audit.log_tool_call(
                            session_id=session_id,
                            tool_name=event.get("tool", ""),
                            detail=event,
                        )
                    elif event["type"] == "result":
                        # Capture SDK session ID for future continuation
                        if event.get("session_id"):
                            self._sdk_sessions[session_id] = event["session_id"]
                    yield event

        except ClaudeSDKError as e:
            # Check if we already got useful output despite the error
            if assistant_text_parts:
                logger.warning(
                    "SDK error after partial response in session %s: %s",
                    session_id, e,
                )
            else:
                logger.exception("Claude SDK error in session %s", session_id)
                yield {"type": "error", "error": str(e)}
                return
        except Exception as e:
            logger.exception("Unexpected error in session %s", session_id)
            yield {"type": "error", "error": str(e)}
            return

        # Record assistant turn
        full_response = "".join(assistant_text_parts)
        await self._sessions.add_turn(
            session_id, "assistant", full_response, tool_calls_collected
        )

        yield {"type": "done"}

    def _process_message(self, message: Any) -> list[dict[str, Any]]:
        """Convert a Claude SDK message to SSE event dicts."""
        events = []

        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    events.append({"type": "text", "text": block.text})
                elif isinstance(block, ToolUseBlock):
                    events.append({
                        "type": "tool_use",
                        "tool": block.name,
                        "tool_use_id": block.id,
                        "input": block.input,
                    })
                elif isinstance(block, ToolResultBlock):
                    events.append({
                        "type": "tool_result",
                        "tool_use_id": block.tool_use_id,
                        "content": block.content,
                        "is_error": block.is_error,
                    })
        elif isinstance(message, ResultMessage):
            events.append({
                "type": "result",
                "subtype": message.subtype,
                "duration_ms": message.duration_ms,
                "num_turns": message.num_turns,
                "session_id": message.session_id,
                "total_cost_usd": message.total_cost_usd,
                "result": message.result,
            })

        return events

    async def close_session(self, session_id: str) -> None:
        self._histories.pop(session_id, None)
        self._sdk_sessions.pop(session_id, None)
        await self._sessions.close(session_id)
