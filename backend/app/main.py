"""Punto de entrada de la API de Finanzas del Hogar."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import (
    auth,
    accounts,
    transactions,
    categories,
    budgets,
    recurring,
    debts,
    goals,
    dashboard,
    bot,
)
from app.scheduler import start_scheduler, shutdown_scheduler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("finanzas")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Iniciando Finanzas del Hogar (TZ=%s)", settings.timezone)
    start_scheduler()
    yield
    shutdown_scheduler()


app = FastAPI(
    title="Finanzas del Hogar",
    description="API de finanzas personales para una pareja (panel web + bot de Telegram).",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS: en producción todo pasa por Caddy (mismo origen). La autenticación va por
# headers (no cookies), por eso allow_credentials=False y podemos usar "*" de forma
# válida. Ajustar allow_origins si algún día se sirve el frontend en otro dominio.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["infra"])
def health():
    """Healthcheck simple."""
    return {"status": "ok", "app": "finanzas-hogar"}


# Routers
app.include_router(auth.router)
app.include_router(accounts.router)
app.include_router(transactions.router)
app.include_router(categories.router)
app.include_router(budgets.router)
app.include_router(recurring.router)
app.include_router(debts.router)
app.include_router(goals.router)
app.include_router(dashboard.router)
app.include_router(bot.router)
