"""One logging setup for the API, scripts and eval runs."""
from __future__ import annotations

import logging
import os

_FORMAT = "%(asctime)s %(levelname)-7s %(name)s | %(message)s"


def setup_logging(level: str | None = None) -> None:
    """Idempotent basicConfig call. Level comes from MUNSHI_LOG_LEVEL (default INFO)."""
    logging.basicConfig(level=(level or os.getenv("MUNSHI_LOG_LEVEL", "INFO")).upper(), format=_FORMAT)
