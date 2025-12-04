from __future__ import annotations

from typing import Annotated
import logging

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from epic_events.core.security import decode_token
from epic_events.core.settings import get_settings
from epic_events.core.logging_config import configure_logging
from epic_events.domain.models import Department
from epic_events.services.users import get_user_by_id
from epic_events.telemetry.sentry import init_sentry

logger = logging.getLogger(__name__)


class CurrentUser:
    def __init__(self, id: int, email: str, department: Department):
        self.id = id
        self.email = email
        self.department = department


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)]
) -> CurrentUser:
    if not creds:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer token",
        )
    try:
        payload = decode_token(creds.credentials)
        uid = int(payload.get("sub"))
    except Exception:
        logger.warning("Token invalide reçu", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    user = get_user_by_id(uid)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User inactive or not found",
        )

    return CurrentUser(id=user.id, email=user.email, department=user.department)


def require_departments(*allowed: Department):
    def dep(cu: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUser:
        if allowed and cu.department not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Forbidden",
            )
        return cu

    return dep


def init_app_deps(app: FastAPI) -> None:
    """
    Initialise les dépendances globales de l'API (settings, logging, Sentry).
    Appelée une seule fois à la création de l'application (epic_events.app).
    """
    configure_logging()
    settings = get_settings()
    app.state.settings = settings

    init_sentry(settings.SENTRY_DSN)
    logger.info("Dépendances API initialisées (ENV=%s).", settings.ENV)
