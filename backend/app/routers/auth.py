"""Endpoints de autenticación: PIN de sitio y selección de usuario."""
import logging

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.config import settings
from app.deps import DbDep, PinDep
from app.models import User
from app.schemas import (
    AuthConfig,
    PinRequest,
    PinResponse,
    SelectUserRequest,
    SelectUserResponse,
    UserOut,
)
from app.security import create_token

logger = logging.getLogger("finanzas.auth")

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.get("/config", response_model=AuthConfig)
def auth_config():
    """Indica a la UI si el PIN está activo y la localización."""
    return AuthConfig(
        pin_enabled=settings.pin_enabled,
        currency=settings.currency,
        timezone=settings.timezone,
    )


@router.post("/pin", response_model=PinResponse)
def verify_pin(payload: PinRequest):
    """Verifica el PIN de sitio y emite un token de dispositivo."""
    if not settings.pin_enabled:
        # PIN desactivado: se emite igual un token válido.
        return PinResponse(token=create_token("device", "pin", days=3650))
    if payload.pin.strip() != settings.site_access_pin.strip():
        logger.warning("Intento de PIN fallido.")
        raise HTTPException(status_code=401, detail="PIN incorrecto.")
    return PinResponse(token=create_token("device", "pin", days=3650))


@router.get("/users", dependencies=[PinDep], response_model=list[UserOut])
def list_users(db: DbDep):
    return db.scalars(select(User).order_by(User.id)).all()


@router.post("/select-user", dependencies=[PinDep], response_model=SelectUserResponse)
def select_user(payload: SelectUserRequest, db: DbDep):
    user = db.scalar(select(User).where(User.key == payload.user_key))
    if user is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    token = create_token(user.key, "user", days=settings.session_days)
    return SelectUserResponse(token=token, user=UserOut.model_validate(user))
