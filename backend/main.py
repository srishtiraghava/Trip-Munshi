"""Convenience ASGI entry point. Run from backend/: `uvicorn main:app --reload --port 8000`."""
from munshi.api import app

__all__ = ["app"]
