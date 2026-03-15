"""MCP Bridge — wraps builtin skill tool functions as a stdio MCP server script.

Generates a temporary Python script that runs as a standalone MCP server,
bridging builtin tool functions to the Claude SDK via stdio transport.
"""

from __future__ import annotations

import json
import sys
import textwrap
from pathlib import Path

from agent_runtime.core.skill_package import SkillPackage


def generate_mcp_server_script(package: SkillPackage) -> str:
    """Generate a standalone MCP server script for a builtin skill."""
    module_path = package.directory / f"{package.module}.py"

    # Build tool registration code
    tool_registrations = []
    for tool_name in package.tools:
        tool_registrations.append(f'    "{tool_name}"')

    tools_list = ",\n".join(tool_registrations)

    script = textwrap.dedent(f"""\
        #!/usr/bin/env python3
        \"\"\"Auto-generated MCP server for skill: {package.name}\"\"\"
        import sys
        import json
        import importlib.util
        import inspect

        # Load the skill module
        spec = importlib.util.spec_from_file_location("skill_module", {str(module_path)!r})
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        TOOL_NAMES = [
        {tools_list}
        ]

        def get_tool_schema(func, name):
            sig = inspect.signature(func)
            properties = {{}}
            required = []
            type_map = {{str: "string", int: "integer", float: "number", bool: "boolean", list: "array", dict: "object"}}
            for pname, param in sig.parameters.items():
                ann = param.annotation if param.annotation is not inspect.Parameter.empty else str
                json_type = type_map.get(ann, "string")
                prop = {{"type": json_type}}
                if func.__doc__:
                    for line in func.__doc__.split("\\n"):
                        stripped = line.strip()
                        if stripped.startswith(f"{{pname}}:"):
                            prop["description"] = stripped[len(pname)+1:].strip()
                            break
                properties[pname] = prop
                if param.default is inspect.Parameter.empty:
                    required.append(pname)
            schema = {{"type": "object", "properties": properties}}
            if required:
                schema["required"] = required
            return schema

        def build_tools_list():
            tools = []
            for name in TOOL_NAMES:
                func = getattr(module, name, None)
                if func is None:
                    continue
                desc = (func.__doc__ or name).split("\\n")[0].strip()
                schema = get_tool_schema(func, name)
                tools.append({{"name": name, "description": desc, "inputSchema": schema}})
            return tools

        def handle_request(req):
            method = req.get("method", "")
            req_id = req.get("id")

            if method == "initialize":
                return {{"jsonrpc": "2.0", "id": req_id, "result": {{
                    "protocolVersion": "2024-11-05",
                    "capabilities": {{"tools": {{}}}},
                    "serverInfo": {{"name": {package.name!r}, "version": {package.version!r}}}
                }}}}
            elif method == "notifications/initialized":
                return None  # notification, no response
            elif method == "tools/list":
                return {{"jsonrpc": "2.0", "id": req_id, "result": {{"tools": build_tools_list()}}}}
            elif method == "tools/call":
                params = req.get("params", {{}})
                tool_name = params.get("name", "")
                arguments = params.get("arguments", {{}})
                func = getattr(module, tool_name, None)
                if func is None:
                    return {{"jsonrpc": "2.0", "id": req_id, "result": {{
                        "content": [{{"type": "text", "text": f"Tool not found: {{tool_name}}"}}],
                        "isError": True
                    }}}}
                try:
                    result = func(**arguments)
                    return {{"jsonrpc": "2.0", "id": req_id, "result": {{
                        "content": [{{"type": "text", "text": str(result)}}]
                    }}}}
                except Exception as e:
                    return {{"jsonrpc": "2.0", "id": req_id, "result": {{
                        "content": [{{"type": "text", "text": f"Error: {{e}}"}}],
                        "isError": True
                    }}}}
            elif method == "ping":
                return {{"jsonrpc": "2.0", "id": req_id, "result": {{}}}}
            else:
                return {{"jsonrpc": "2.0", "id": req_id, "error": {{
                    "code": -32601, "message": f"Method not found: {{method}}"
                }}}}

        def main():
            for line in sys.stdin:
                line = line.strip()
                if not line:
                    continue
                try:
                    req = json.loads(line)
                    resp = handle_request(req)
                    if resp is not None:
                        sys.stdout.write(json.dumps(resp) + "\\n")
                        sys.stdout.flush()
                except json.JSONDecodeError:
                    pass
                except Exception as e:
                    err = {{"jsonrpc": "2.0", "id": None, "error": {{"code": -32603, "message": str(e)}}}}
                    sys.stdout.write(json.dumps(err) + "\\n")
                    sys.stdout.flush()

        if __name__ == "__main__":
            main()
    """)
    return script


def write_mcp_server_script(package: SkillPackage, output_dir: Path) -> Path:
    """Write the generated MCP server script to disk and return its path."""
    output_dir.mkdir(parents=True, exist_ok=True)
    script_path = output_dir / f"_mcp_{package.name}.py"
    script_path.write_text(generate_mcp_server_script(package))
    return script_path
