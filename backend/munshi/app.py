"""ASGI application factory.

    cd backend && uvicorn munshi.app:app --reload --port 8000

All HTTP routes live in :mod:`munshi.api`; this module only wires cross-cutting
concerns (CORS, static media, logging) and exposes the app object.
"""
from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from munshi import __version__
from munshi.api import api_router
from munshi.core import config
from munshi.core.logging import setup_logging


def create_app() -> FastAPI:
    """Build a fresh FastAPI app. Handy for tests that need isolation."""
    setup_logging()
    app = FastAPI(title="Trip Munshi API", version=__version__)

    origins = [o.strip() for o in os.getenv(
        "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",") if o.strip()]
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])

    app.include_router(api_router)
    app.mount("/media", StaticFiles(directory=config.MEDIA, check_dir=False), name="media")
    return app


app = create_app()
