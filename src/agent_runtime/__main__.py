"""Entry point: python -m agent_runtime"""

import uvicorn

from agent_runtime.config import settings


def main():
    uvicorn.run(
        "agent_runtime.app:create_app",
        factory=True,
        host=settings.host,
        port=settings.port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
