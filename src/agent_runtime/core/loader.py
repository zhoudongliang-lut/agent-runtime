"""SkillLoader — load skills as MCP server configs for Claude SDK."""

from __future__ import annotations

import importlib
import importlib.util
import logging
import sys
from pathlib import Path
from typing import Any

from agent_runtime.config import settings
from agent_runtime.core.mcp_bridge import write_mcp_server_script
from agent_runtime.core.skill_package import SkillPackage

logger = logging.getLogger(__name__)


class LoadedSkill:
    """Tracks a loaded skill and its cleanup requirements."""

    def __init__(
        self,
        package: SkillPackage,
        mcp_config: dict[str, Any],
    ):
        self.package = package
        self.mcp_config = mcp_config  # stdio MCP server config for Claude SDK


class SkillLoader:
    """Loads SkillPackages into MCP server configurations."""

    async def load(self, package: SkillPackage) -> LoadedSkill:
        if package.mode == "builtin":
            return await self.load_builtin(package)
        elif package.mode == "external":
            return await self.load_external(package)
        else:
            raise ValueError(f"Unknown skill mode: {package.mode}")

    async def load_builtin(self, package: SkillPackage) -> LoadedSkill:
        """Load a builtin skill by generating a stdio MCP server bridge script."""
        module_path = package.directory / f"{package.module}.py"
        if not module_path.exists():
            raise FileNotFoundError(f"Module {module_path} not found")

        # Verify the module can be imported and tools exist
        spec = importlib.util.spec_from_file_location(
            f"skill_{package.name}.{package.module}", module_path
        )
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load module from {module_path}")

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        found_tools = []
        for tool_name in package.tools:
            func = getattr(module, tool_name, None)
            if func is None:
                logger.warning("Tool %s not found in %s", tool_name, module_path)
            else:
                found_tools.append(tool_name)

        # Clean up — we only needed to verify
        mod_key = spec.name
        sys.modules.pop(mod_key, None)

        # Generate a standalone MCP server script
        bridge_dir = settings.data_dir / "mcp_bridges"
        script_path = write_mcp_server_script(package, bridge_dir)

        # Use the same Python interpreter
        python_path = sys.executable

        mcp_config = {
            "command": python_path,
            "args": [str(script_path)],
        }

        logger.info(
            "Loaded builtin skill %s with %d tools via MCP bridge: %s",
            package.name,
            len(found_tools),
            found_tools,
        )
        return LoadedSkill(package, mcp_config)

    async def load_external(self, package: SkillPackage) -> LoadedSkill:
        """Load an external skill as a subprocess MCP server config."""
        command = package.command
        args = list(package.args)

        if not Path(command).is_absolute():
            if command not in ("python", "python3", "node", "npx", "deno"):
                command = str(package.directory / command)

        resolved_args = []
        for arg in args:
            arg_path = package.directory / arg
            if arg_path.exists():
                resolved_args.append(str(arg_path))
            else:
                resolved_args.append(arg)

        mcp_config = {
            "command": command,
            "args": resolved_args,
            "env": package.env,
        }

        logger.info("Configured external skill %s: %s %s", package.name, command, args)
        return LoadedSkill(package, mcp_config)

    async def unload(self, loaded: LoadedSkill) -> None:
        """Clean up a loaded skill."""
        name = loaded.package.name
        # Clean up bridge script
        bridge_path = settings.data_dir / "mcp_bridges" / f"_mcp_{name}.py"
        if bridge_path.exists():
            bridge_path.unlink()
        logger.info("Unloaded skill %s", name)
