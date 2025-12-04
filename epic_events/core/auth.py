from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from functools import wraps
from pathlib import Path
from typing import Any, Optional, Union

import click
import jwt
from passlib.context import CryptContext

from epic_events.core.settings import get_settings

# ---------------------------------------------------------------------------
# Password hashing (argon2)
# ---------------------------------------------------------------------------

_pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def hash_password(plain: str) -> str:
    return _pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return _pwd_context.verify(plain, hashed)


# ---------------------------------------------------------------------------
# JWT helpers
# ---------------------------------------------------------------------------


def encode_token(sub: str, expires_in: Optional[int] = None, **extra: Any) -> str:
    settings = get_settings()
    secret = settings.JWT_SECRET
    algorithm = getattr(settings, "JWT_ALGORITHM", "HS256")
    ttl = int(expires_in or getattr(settings, "JWT_EXPIRES_IN", 3600))

    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": sub,
        "iat": int(now.timestamp()),
        "nbf": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=ttl)).timestamp()),
    }
    if extra:
        payload.update(extra)

    return jwt.encode(payload, secret, algorithm=algorithm)


def decode_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    secret = settings.JWT_SECRET
    algorithm = getattr(settings, "JWT_ALGORITHM", "HS256")
    return jwt.decode(token, secret, algorithms=[algorithm])


# ---------------------------------------------------------------------------
# CLI auth helpers (utilisés par epic_events/cli/*)
# ---------------------------------------------------------------------------

TOKEN_DIR = Path.home() / ".epic_events"
TOKEN_FILE = TOKEN_DIR / "token.json"
# Back-compat pour anciens imports internes
_TOKEN_FILE = TOKEN_FILE


def _read_saved_token() -> str:
    """
    Lit ~/.epic_events/token.json.
    Accepte: {"access_token": "..."} ou {"token": "..."} ou la chaîne brute.
    """
    if not TOKEN_FILE.exists():
        raise click.ClickException(
            "Non connecté. Lance d'abord: python -m epic_events auth login ..."
        )

    raw = TOKEN_FILE.read_text(encoding="utf-8").strip()
    try:
        obj = json.loads(raw)
        if isinstance(obj, dict):
            for key in ("access_token", "token"):
                if key in obj and isinstance(obj[key], str):
                    return obj[key]
        if isinstance(obj, str):
            return obj
    except json.JSONDecodeError:
        if raw:
            return raw

    raise click.ClickException("Fichier de token invalide. Reconnecte-toi.")


def require_current_user() -> dict[str, Any]:
    """Retourne les claims du JWT courant (échec propre si absent/expiré)."""
    try:
        token = _read_saved_token()
        claims = decode_token(token)
    except Exception as exc:
        raise click.ClickException(f"Token invalide: {exc}") from exc

    claims.setdefault("email", claims.get("sub"))
    return claims


def _norm_dept(v: Union[str, Any]) -> str:
    if hasattr(v, "name"):
        return str(getattr(v, "name")).upper()
    return str(v).upper()


def ensure_department(current_user: dict[str, Any], *allowed: Union[str, Any]) -> None:
    """Vérifie que current_user['department'] est bien autorisé."""
    if not allowed:
        return
    dept = _norm_dept(current_user.get("department", ""))
    allowed_norm = {_norm_dept(x) for x in allowed}
    if dept not in allowed_norm:
        raise click.ClickException(
            f"Droit insuffisant: département requis {sorted(allowed_norm)} (vous={dept})."
        )


def requires_department(*allowed: Union[str, Any]):
    """Décorateur Click pour restreindre par département."""

    def deco(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            user = require_current_user()
            ensure_department(user, *allowed)
            return func(*args, **kwargs)

        return wrapper

    return deco
