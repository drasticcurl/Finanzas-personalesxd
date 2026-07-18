"""Dependencias de autenticación por headers.

Headers usados:
- X-Site-Pin-Token : JWT de dispositivo (emitido al validar el PIN de sitio).
- X-User-Key       : usuario activo ('lucho' | 'abril').
- X-Internal-Key   : clave interna para la comunicación backend <-> bot.
"""
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User
from app.security import decode_token

DbDep = Annotated[Session, Depends(get_db)]


def require_pin(x_site_pin_token: str | None = Header(default=None)) -> None:
    """Valida el token de PIN de sitio, salvo que el PIN esté desactivado."""
    if not settings.pin_enabled:
        return
    if not x_site_pin_token or decode_token(x_site_pin_token, expected_kind="pin") is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="PIN de sitio requerido o inválido.",
        )


def get_current_user(
    db: DbDep,
    x_user_key: str | None = Header(default=None),
) -> User:
    """Resuelve el usuario activo a partir de X-User-Key."""
    if not x_user_key:
        raise HTTPException(status_code=401, detail="Falta el usuario activo (X-User-Key).")
    user = db.scalar(select(User).where(User.key == x_user_key))
    if user is None:
        raise HTTPException(status_code=401, detail="Usuario no válido.")
    return user


def require_internal(x_internal_key: str | None = Header(default=None)) -> None:
    """Valida la clave interna backend<->bot."""
    if not x_internal_key or x_internal_key != settings.internal_api_key:
        raise HTTPException(status_code=403, detail="Clave interna inválida.")


# Combinaciones frecuentes
PinDep = Depends(require_pin)
UserDep = Annotated[User, Depends(get_current_user)]
InternalDep = Depends(require_internal)
