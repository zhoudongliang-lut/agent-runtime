"""FastAPI application factory with lifespan management."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from agent_runtime import __version__
from agent_runtime.api.router import api_router
from agent_runtime.deps import init_services, get_registry
from agent_runtime.models.db import close_db, init_db
from agent_runtime.web.ui import mount_spa

logger = logging.getLogger("agent_runtime")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    # Startup
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )
    logger.info("Agent Runtime v%s starting...", __version__)

    from agent_runtime.sdk_patch import patch_sdk
    patch_sdk()

    await init_db()
    init_services()

    registry = get_registry()
    registered = await registry.scan_and_register()
    logger.info("Registered %d skills: %s", len(registered), registered)
    await registry.auto_enable_from_db()

    logger.info("Ready.")
    yield

    # Shutdown
    logger.info("Shutting down...")
    await close_db()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Agent Runtime",
        version=__version__,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)
    mount_spa(app)

    return app
