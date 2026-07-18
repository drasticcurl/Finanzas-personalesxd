"""Cliente HTTP hacia los endpoints internos del backend."""
import logging

import httpx

from app.config import config

logger = logging.getLogger("bot.api")


class ApiClient:
    def __init__(self) -> None:
        self.base = config.backend_base_url.rstrip("/")
        self.headers = {"X-Internal-Key": config.internal_api_key}

    async def _request(self, method: str, path: str, **kwargs) -> httpx.Response | None:
        url = f"{self.base}{path}"
        # Fusiona los headers internos con los extra que venga en kwargs (ej. X-User-Key).
        headers = {**self.headers, **kwargs.pop("headers", {})}
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.request(method, url, headers=headers, **kwargs)
                return resp
        except httpx.HTTPError as exc:
            logger.error("Error de red hacia backend %s: %s", url, exc)
            return None

    # ---- Vinculación ----
    async def resolve_chat(self, chat_id: int) -> dict | None:
        resp = await self._request("GET", f"/api/bot/resolve/{chat_id}")
        if resp is None or resp.status_code != 200:
            return None
        data = resp.json()
        return data if data else None

    async def link_chat(self, chat_id: int, user_key: str) -> dict | None:
        resp = await self._request(
            "POST", "/api/bot/link", json={"chat_id": chat_id, "user_key": user_key}
        )
        return resp.json() if resp and resp.status_code == 200 else None

    # ---- Datos de referencia ----
    async def get_accounts(self) -> list[dict]:
        resp = await self._request("GET", "/api/bot/balances")
        if resp and resp.status_code == 200:
            return resp.json().get("accounts", [])
        return []

    async def get_balances(self) -> dict | None:
        resp = await self._request("GET", "/api/bot/balances")
        return resp.json() if resp and resp.status_code == 200 else None

    async def get_month_summary(self) -> dict | None:
        resp = await self._request("GET", "/api/bot/month-summary")
        return resp.json() if resp and resp.status_code == 200 else None

    async def get_categories(self) -> list[dict]:
        # Nota: /api/categories exige pin+user; para el bot exponemos vía balances/ref.
        # Usamos el endpoint interno de categorías si existe; si no, devolvemos [].
        resp = await self._request("GET", "/api/bot/categories")
        if resp and resp.status_code == 200:
            return resp.json()
        return []

    async def get_budgets_summary(self) -> list[dict]:
        resp = await self._request("GET", "/api/bot/budgets")
        if resp and resp.status_code == 200:
            return resp.json()
        return []

    # ---- Alta rápida de movimiento ----
    async def quick_tx(self, payload: dict) -> tuple[bool, dict | str]:
        resp = await self._request("POST", "/api/bot/quick-tx", json=payload)
        if resp is None:
            return False, "No pude conectar con el servidor."
        if resp.status_code == 201:
            return True, resp.json()
        try:
            return False, resp.json().get("detail", "Error desconocido.")
        except Exception:  # noqa: BLE001
            return False, "Error desconocido."

    # ---- Recurrentes ----
    async def resolve_recurring(self, action: str, item_id: int, user_key: str | None) -> dict | None:
        headers = {"X-User-Key": user_key} if user_key else {}
        resp = await self._request(
            "POST", f"/api/recurring/occurrences/{item_id}/{action}", headers=headers
        )
        return resp.json() if resp and resp.status_code == 200 else None


api = ApiClient()
