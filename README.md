# 💠 Finanzas del Hogar

App de finanzas personales para una **pareja** (Lucho y Abril), con **panel web** y **bot de Telegram**, inspirada en *Wallet by BudgetBakers*. Carga 100% manual, moneda única **EUR**, idioma español, zona horaria **Europe/Lisbon**. Pensada para correr en una **VPS Hetzner (4 GB)** con Docker.

> El diseño y los requisitos completos están en [`.kiro/specs/finanzas-hogar/`](.kiro/specs/finanzas-hogar/).

## Características

- **Cuentas** de varios tipos (efectivo, banco, tarjeta, billetera, cripto-estable, otros) con saldo inicial y "dueño" como etiqueta.
- **Movimientos**: gastos, ingresos y **transferencias** entre cuentas.
- **Categorías** grandes + subcategorías, predefinidas y editables.
- **Presupuestos** mensuales por categoría con **alertas 80% / 100%** por Telegram (solo a los usuarios asignados).
- **Recurrentes** con **aprobación manual** (el bot avisa el día del vencimiento: Sí / No / Posponer; nada se descuenta solo).
- **Deudas** con terceros (me deben / yo debo) con **pagos parciales** que impactan el saldo.
- **Metas** de ahorro con aportes manuales.
- **Dashboard** con gráficos (saldo total, gasto/ingreso del mes, gasto por categoría, evolución mensual, últimos movimientos).
- **Bot de Telegram**: carga por lenguaje natural (OpenAI + fallback por reglas), comandos/botones, consultas y **resúmenes semanal/mensual**.
- Estética **"Apple liquid glass"** (glassmorphism), responsive mobile-first, tema claro/oscuro.

## Arquitectura

```
Internet (HTTPS) → Caddy ─┬─ /api/* → backend (FastAPI + APScheduler)
                          └─ /*     → frontend (React SPA vía nginx)
              backend ── PostgreSQL 16
              bot (python-telegram-bot) ── backend (clave interna) + Telegram + OpenAI
              backup (pg_dump diario + retención)
```

| Servicio  | Tecnología                         |
|-----------|------------------------------------|
| backend   | Python 3.12 · FastAPI · SQLAlchemy 2 · Alembic · APScheduler |
| bot       | Python 3.12 · python-telegram-bot 21 · openai |
| frontend  | React 18 · Vite · TanStack Query · Recharts |
| db        | PostgreSQL 16 |
| proxy     | Caddy 2 (HTTPS automático) |
| backup    | postgres:16-alpine + cron |

## Estructura del repo

```
.
├── backend/            # API FastAPI + lógica + scheduler
│   ├── app/
│   │   ├── models.py enums.py schemas.py config.py database.py
│   │   ├── security.py deps.py seed.py scheduler.py main.py
│   │   ├── services/   # balances, budgets, recurring, debts, goals, reports, summaries, telegram, dates
│   │   └── routers/    # auth, accounts, transactions, categories, budgets, recurring, debts, goals, dashboard, bot
│   └── alembic/        # migraciones
├── bot/                # bot de Telegram (long polling)
│   └── app/            # config, api_client, nlp, handlers, formatting, main
├── frontend/           # SPA React
│   └── src/            # pages, components, context, api, utils, styles
├── deploy/
│   ├── Caddyfile
│   └── backup/         # Dockerfile + backup.sh + entrypoint.sh
├── docker-compose.yml
├── .env.example
└── .kiro/specs/finanzas-hogar/   # requirements.md, design.md, tasks.md
```

## Puesta en marcha (desarrollo local)

Requisitos: Docker + Docker Compose.

```bash
cp .env.example .env
# Editá .env: PIN, JWT_SECRET, INTERNAL_API_KEY, TELEGRAM_BOT_TOKEN, OPENAI_API_KEY, etc.
docker compose up -d --build
```

- Panel: http://localhost (vía Caddy) — en dev también `frontend` con `npm run dev` (proxy a `:8000`).
- API: `http://localhost/api/health`.
- El backend aplica migraciones (`alembic upgrade head`) y hace el **seed** de usuarios y categorías al arrancar.

## Despliegue en VPS Hetzner + DuckDNS

1. **VPS**: creá un servidor Hetzner (Ubuntu 22.04, 4 GB). Instalá Docker y el plugin de Compose:
   ```bash
   curl -fsSL https://get.docker.com | sh
   ```
2. **DuckDNS**: creá un subdominio (ej. `finanzas.duckdns.org`) y apuntalo a la **IP pública** de la VPS. Guardá tu token.
3. **Repo y env**:
   ```bash
   git clone <tu-repo-privado> finanzas && cd finanzas
   cp .env.example .env && nano .env
   ```
   Completá al menos:
   - `DUCKDNS_DOMAIN`, `ACME_EMAIL`
   - `SITE_ACCESS_PIN` (4 dígitos, o vacío para desactivar)
   - `JWT_SECRET`, `INTERNAL_API_KEY` (valores largos y aleatorios)
   - `TELEGRAM_BOT_TOKEN` (de @BotFather), `OPENAI_API_KEY`
   - `POSTGRES_PASSWORD` y ajustá `DATABASE_URL` con esa clave.
4. **Puertos**: abrí 80 y 443 en el firewall de Hetzner.
5. **Levantar**:
   ```bash
   docker compose up -d --build
   ```
   Caddy obtiene el certificado TLS automáticamente para tu dominio DuckDNS.
6. **Bot**: abrí Telegram, buscá tu bot, `/start` y elegí quién sos (Lucho o Abril) para vincular el chat.

### Memoria (VPS 4 GB)

`docker-compose.yml` define `mem_limit` por servicio (db 512m, backend 640m, bot 512m, frontend/caddy/backup 128m). Ajustá si hace falta.

## Backups

- El servicio `backup` ejecuta `pg_dump` según `BACKUP_CRON` (default `0 3 * * *`, 03:00) y guarda `finanzas_YYYYMMDD_HHMM.sql.gz` en `./backups` de la VPS.
- **Retención**: `BACKUP_RETENTION_DAYS` (default **7**); los más antiguos se borran.
- **Restaurar** un backup:
  ```bash
  gunzip -c backups/finanzas_YYYYMMDD_HHMM.sql.gz | \
    docker compose exec -T db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"
  ```

## Seguridad

- **PIN de sitio** de 4 dígitos (JWT de dispositivo). Desactivable dejando `SITE_ACCESS_PIN` vacío.
- **Sesión de usuario** por JWT (`SESSION_DAYS`, default 30). Sin contraseña individual (por diseño).
- **Clave interna** `INTERNAL_API_KEY` protege los endpoints `/api/bot/*` y de resolución de recurrentes (backend ↔ bot).
- Todos los **secretos** viven en `.env` (nunca en el código).
- Tráfico externo por **HTTPS** (Caddy). El bot usa **long polling** (no expone webhook).

## Variables de entorno

Ver [`.env.example`](.env.example) para la lista completa y comentada.

## Trabajos automáticos (scheduler, Europe/Lisbon)

| Job | Cadencia (default) |
|-----|--------------------|
| Recordatorios de recurrentes | diario 09:00 (`RECURRING_CHECK_CRON`) |
| Evaluación de alertas de presupuesto | cada hora (+ tras cada gasto) |
| Resumen semanal | lunes 09:00 (`SUMMARY_WEEKLY_CRON`) |
| Resumen mensual | día 1 09:00 (`SUMMARY_MONTHLY_CRON`) |
| Backup de la base | diario 03:00 (`BACKUP_CRON`) |

## Notas

- Cripto-estable (USDT/EURC) se maneja como **saldo manual en EUR**, sin cotizaciones en vivo.
- Sin multi-moneda, sin escaneo de tickets, sin sincronización bancaria (todo manual).
- El modelo de OpenAI es configurable con `OPENAI_MODEL`; si OpenAI falla o se desactiva (`OPENAI_ENABLED=false`), el bot sigue operando con el parser por reglas.
