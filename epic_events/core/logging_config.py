from __future__ import annotations

import logging
import sys

from epic_events.core.settings import get_settings


def configure_logging() -> None:
    """
    Configure le logger racine de l'application.

    - DEBUG en développement (ENV=development)
    - INFO sinon
    - Sortie sur stdout pour être compatible Docker
    """
    settings = get_settings()
    level = logging.DEBUG if settings.ENV == "development" else logging.INFO

    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True,  # écrase une config précédente si besoin
    )
