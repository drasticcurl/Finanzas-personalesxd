"""Utilidades de seguridad: emisión/validación de JWT."""
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

from app.config import settings

ALGORITHM = "HS256"


def create_token(subject: str, kind: str, days: int | None = None) -> str:
    """Crea un JWT firmado. `kind` distingue 'pin' (dispositivo) y 'user' (sesión)."""
    now = datetime.now(timezone.utc)
    payload: dict = {"sub": subject, "kind": kind, "iat": now}
    if days is not None:
        payload["exp"] = now + timedelta(days=days)
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_token(token: str, expected_kind: str | None = None) -> dict | None:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
    except JWTError:
        return None
    if expected_kind is not None and payload.get("kind") != expected_kind:
        return None
    return payload
