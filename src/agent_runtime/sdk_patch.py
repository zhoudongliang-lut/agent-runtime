"""Monkey-patch claude-code-sdk to handle unknown message types gracefully.

SDK 0.0.25 raises MessageParseError on 'rate_limit_event' and other
unknown message types. This patch makes it return a sentinel object instead,
which consumers can skip.
"""

import logging

logger = logging.getLogger(__name__)

# Sentinel for skipped messages
SKIPPED_MESSAGE = type("SkippedMessage", (), {"__repr__": lambda self: "SkippedMessage"})()


def patch_sdk():
    """Patch the SDK message parser to skip unknown message types."""
    try:
        from claude_code_sdk._internal import message_parser as mp

        _original_parse = mp.parse_message

        def _patched_parse(data):
            try:
                return _original_parse(data)
            except mp.MessageParseError as e:
                if "Unknown message type" in str(e):
                    msg_type = data.get("type", "?")
                    logger.debug("Skipping unknown SDK message type: %s", msg_type)
                    return SKIPPED_MESSAGE
                raise

        mp.parse_message = _patched_parse

        # Also patch the reference in client.py (it does `from .message_parser import parse_message`)
        try:
            from claude_code_sdk._internal import client as cl

            cl.parse_message = _patched_parse
        except Exception:
            pass

        logger.info("Patched claude-code-sdk message parser (unknown type tolerance)")
    except Exception:
        logger.warning("Failed to patch claude-code-sdk, some features may not work")
