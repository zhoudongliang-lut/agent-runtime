"""Code execution skill — run Python code."""

from __future__ import annotations

import io
import json
import sys
import traceback
from contextlib import redirect_stdout, redirect_stderr


def run_python(code: str, timeout_seconds: int = 30) -> str:
    """Execute Python code and return the output.

    Args:
        code: Python code to execute.
        timeout_seconds: Maximum execution time (note: enforced at agent level).

    Returns:
        JSON with stdout, stderr, and any return value.
    """
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    result = {"stdout": "", "stderr": "", "error": None, "return_value": None}

    try:
        with redirect_stdout(stdout_buf), redirect_stderr(stderr_buf):
            # Execute in a restricted namespace
            namespace = {"__builtins__": __builtins__}
            exec(code, namespace)

            # Capture last expression value if available
            if "_result" in namespace:
                result["return_value"] = str(namespace["_result"])

    except Exception as e:
        result["error"] = traceback.format_exc()

    result["stdout"] = stdout_buf.getvalue()
    result["stderr"] = stderr_buf.getvalue()

    return json.dumps(result, ensure_ascii=False)
