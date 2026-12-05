"""Convenience ASGI entry point: `uvicorn main:app --reload --port 8000`."""
from munshi.app import app

__all__ = ["app"]
