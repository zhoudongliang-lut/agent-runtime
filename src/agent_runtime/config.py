"""Application configuration via environment variables."""

from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    host: str = "127.0.0.1"
    port: int = 8420
    api_token: str = ""  # Empty = auth disabled (dev mode)
    skills_dir: Path = Path("./skills")
    data_dir: Path = Path("./data")
    default_max_turns: int = 30
    default_permission_mode: str = "acceptEdits"
    bash_blocked_commands: list[str] = [
        "rm -rf /",
        "rm -rf /*",
        "mkfs",
        "dd if=",
        ":(){:|:&};:",
        "chmod -R 777 /",
        "wget|sh",
        "curl|sh",
    ]
    model: str = "claude-sonnet-4-20250514"

    model_config = {"env_prefix": "AGENT_"}


settings = Settings()
