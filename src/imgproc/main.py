"""Application factory and ASGI entrypoint for Processamento de Imagens."""
from __future__ import annotations

from fastapi import FastAPI

from imgproc import __version__
from imgproc.api import router as api_router
from imgproc.config import get_settings
from imgproc.logging import configure_logging, get_logger


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()
    configure_logging(settings.log_level, settings.log_json)
    log = get_logger(__name__)

    app = FastAPI(title=settings.app_name, version=__version__)
    app.include_router(api_router)

    @app.get("/health", tags=["system"])
    async def health() -> dict[str, str]:
        """Liveness probe."""
        return {"status": "ok"}

    @app.get("/version", tags=["system"])
    async def version() -> dict[str, str]:
        """Expose the running service version."""
        return {"name": settings.app_name, "version": __version__}

    log.info("app.startup", app=settings.app_name, version=__version__,
             environment=settings.environment)
    return app


app = create_app()
