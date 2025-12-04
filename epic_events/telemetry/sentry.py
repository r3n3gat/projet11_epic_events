from __future__ import annotations

import logging
from typing import Optional

import sentry_sdk

from epic_events.core.settings import get_settings

logger = logging.getLogger(__name__)

# Pour éviter d'initialiser Sentry plusieurs fois dans le même process
_INITIALIZED = False


def init_sentry(dsn: Optional[str] = None, component: Optional[str] = None) -> None:
    """
    Initialise Sentry pour l'application EpicEvents.

    - dsn : DSN Sentry. Si None ou vide, on essaie de le récupérer via settings.SENTRY_DSN.
    - component : permet de taguer la source ('cli', 'api', ...) dans Sentry.
    """
    global _INITIALIZED

    # Si déjà initialisé, on ne refait rien.
    if _INITIALIZED:
        return

    settings = get_settings()

    # Priorité au DSN passé en paramètre, sinon on prend celui des settings
    final_dsn = dsn or getattr(settings, "SENTRY_DSN", None)

    if not final_dsn:
        logger.info("Sentry non configuré (SENTRY_DSN vide).")
        return

    # Traces : optionnel, on prend 0.0 par défaut si pas défini
    traces_sample_rate = float(getattr(settings, "SENTRY_TRACES_SAMPLE_RATE", 0.0))
    environment = getattr(settings, "ENV", "development")

    sentry_sdk.init(
        dsn=final_dsn,
        environment=environment,
        traces_sample_rate=traces_sample_rate,
        send_default_pii=True,  # envoie l'utilisateur si tu le configures
    )

    # Tags utiles pour filtrer dans le dashboard Sentry
    if component:
        sentry_sdk.set_tag("component", component)
    sentry_sdk.set_tag("app", "epic_events")

    _INITIALIZED = True
    logger.info("Sentry initialisé pour l'environnement %s.", environment)
