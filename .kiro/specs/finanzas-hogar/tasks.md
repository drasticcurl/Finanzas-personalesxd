# Plan de Implementación — Finanzas del Hogar

Plan por fases con checkboxes. Cada tarea referencia los **requisitos** (`requirements.md`) que satisface. No se escribe código hasta la aprobación del spec.

- **Fase 1 (MVP)**: infraestructura + backend core + bot básico + dashboard/movimientos/cuentas.
- **Fase 2**: presupuestos + alertas, recurrentes con aprobación, resúmenes.
- **Fase 3**: deudas, metas, reportes avanzados, backups, pulido visual.

---

## Fase 1 — MVP

### 1. Infraestructura base y andamiaje

- [ ] 1.1 Crear estructura del monorepo (`backend/`, `bot/`, `frontend/`, `deploy/`) y `.env.example` con todas las variables de §10 del diseño. _(Req. 13, 14)_
- [ ] 1.2 Escribir `docker-compose.yml` con servicios `caddy`, `frontend`, `backend`, `bot`, `db`, `backup` y límites de memoria. _(Req. 13.1, 13.7)_
- [ ] 1.3 Configurar `Caddyfile` con enrutado `/api/*` → backend y SPA + HTTPS DuckDNS. _(Req. 13.2, 14.4)_
- [ ] 1.4 Configurar servicio PostgreSQL con volumen persistente. _(Req. 13.3)_
- [ ] 1.5 Inicializar backend FastAPI (estructura, config por env, healthcheck `/api/health`). _(Req. 13.6)_

### 2. Modelo de datos y migraciones

- [ ] 2.1 Definir modelos SQLAlchemy y enumeraciones (users, accounts, categories, transactions). _(Req. 2, 3, 4, 5)_
- [ ] 2.2 Configurar Alembic y crear migración inicial. _(Req. 13.3)_
- [ ] 2.3 Seed de usuarios (Lucho/Abril desde env) y catálogo de categorías predefinidas. _(Req. 1.1, 5.1)_

### 3. Autenticación y acceso

- [ ] 3.1 Endpoint `POST /api/auth/pin` + `GET /api/auth/config` (PIN de 4 dígitos, desactivable, JWT de dispositivo, log de fallos). _(Req. 1.2–1.5, 14.1, 14.6)_
- [ ] 3.2 Endpoints `GET /api/users` y `POST /api/auth/select-user` (selección sin contraseña, sesión persistente). _(Req. 1.6–1.8)_
- [ ] 3.3 Middleware de auth por headers (`X-Site-Pin-Token`, `X-User-Key`, `X-Internal-Key`). _(Req. 14.2, 14.3)_

### 4. Backend core: cuentas y movimientos

- [ ] 4.1 CRUD de cuentas con saldo inicial, tipos, dueño (etiqueta) y soft delete. _(Req. 2.1–2.4, 2.7, 2.8)_
- [ ] 4.2 Cálculo de saldo por cuenta y saldo total. _(Req. 2.6, 4.2 diseño §4.1)_
- [ ] 4.3 CRUD de movimientos (gasto/ingreso) con validaciones (importe > 0, fechas pasadas). _(Req. 3.1–3.8)_
- [ ] 4.4 Endpoint de transferencias (registro único, reversión atómica, exclusión de gasto/ingreso). _(Req. 4.1–4.6)_
- [ ] 4.5 CRUD de categorías/subcategorías (árbol de 2 niveles, soft delete). _(Req. 5.2–5.5)_
- [ ] 4.6 Endpoints de dashboard/reportes básicos (saldo total, gasto/ingreso del mes, por categoría, evolución, recientes). _(Req. 10.1, 10.6)_

### 5. Bot de Telegram básico

- [ ] 5.1 Bootstrap del bot (python-telegram-bot, long polling, config por env). _(Req. 11.1)_
- [ ] 5.2 Vinculación de chat ↔ usuario (`/start`, botones Lucho/Abril, `POST /api/bot/link`, `/vincular`). _(Req. 12.1–12.3, 14.5)_
- [ ] 5.3 Comandos estructurados de carga (`/gasto`, `/ingreso`, `/transferencia`) con flujo por botones. _(Req. 11.5, 11.7)_
- [ ] 5.4 Integración NLP con OpenAI (`OPENAI_MODEL`) + tarjeta de confirmación. _(Req. 11.2, 11.3)_
- [ ] 5.5 Fallback por reglas/botones si OpenAI falla o está deshabilitado. _(Req. 11.4)_
- [ ] 5.6 Comandos de consulta (`/saldos`, `/mes`) contra endpoints internos del bot. _(Req. 11.6)_

### 6. Frontend MVP

- [ ] 6.1 Bootstrap React + Vite + Router + TanStack Query + cliente HTTP con headers de auth. _(Req. 10, 14)_
- [ ] 6.2 Pantallas de PIN y selección de usuario. _(Req. 1.2–1.8)_
- [ ] 6.3 Sistema visual glass base (GlassCard/Panel/Modal, tema claro/oscuro, tokens). _(Req. 10.3)_
- [ ] 6.4 Dashboard con gráficos (saldo total, gasto/ingreso mes, por categoría, evolución, recientes). _(Req. 10.1, 10.5)_
- [ ] 6.5 Página de movimientos (lista, filtros, alta de gasto/ingreso/transferencia). _(Req. 3, 4, 10.2)_
- [ ] 6.6 Página de cuentas (lista con saldos, alta/edición/archivar). _(Req. 2)_
- [ ] 6.7 Formato EUR `1.234,56 €` y textos en español; layout responsive mobile-first. _(Req. 2.9, 10.4, 10.3)_

---

## Fase 2 — Presupuestos, recurrentes y resúmenes

### 7. Presupuestos y alertas

- [ ] 7.1 Modelos/migración: `budgets`, `budget_assignees`, `budget_alerts`. _(Req. 6)_
- [ ] 7.2 CRUD de presupuestos por categoría grande con asignación de usuarios. _(Req. 6.1, 6.3)_
- [ ] 7.3 Cálculo de gastado (incluyendo subcategorías), restante y porcentaje del mes. _(Req. 6.2, 6.8, 6.9)_
- [ ] 7.4 Job de evaluación y envío de alertas 80%/100% a usuarios asignados (una vez por mes). _(Req. 6.4–6.7)_
- [ ] 7.5 Frontend: página de presupuestos con progreso y estados. _(Req. 6.8, 10.2)_
- [ ] 7.6 Comando `/presupuesto` en el bot (restante por categoría). _(Req. 11.5, 11.6)_

### 8. Recurrentes con aprobación

- [ ] 8.1 Modelos/migración: `recurring_items`, `recurring_occurrences`. _(Req. 7)_
- [ ] 8.2 CRUD de recurrentes (importe, cuenta, categoría, tipo, día del mes). _(Req. 7.1)_
- [ ] 8.3 Lógica de próximo vencimiento (ajuste día > días del mes) y creación de ocurrencias. _(Req. 7.8, diseño §4.5)_
- [ ] 8.4 Endpoints internos approve/reject/postpone (approve crea transacción y afecta saldo). _(Req. 7.2, 7.4–7.6)_
- [ ] 8.5 Job diario de recordatorios: envío de tarjeta Sí/No/Posponer a ambos; reintento diario. _(Req. 7.3, 7.7, 7.9)_
- [ ] 8.6 Bot: tarjeta de recurrente + callbacks + anti-doble-registro. _(Req. 7.4–7.6, diseño §7.5, §12.2)_
- [ ] 8.7 Frontend: página de gestión de recurrentes. _(Req. 7.1)_

### 9. Resúmenes automáticos

- [ ] 9.1 Servicio de generación de resumen semanal y mensual. _(Req. 12.4, 12.5)_
- [ ] 9.2 Jobs programados (lunes 09:00 y día 1 09:00, Europe/Lisbon) con envío a ambos. _(Req. 12.4–12.6, diseño §8)_
- [ ] 9.3 Omitir usuarios no vinculados sin error. _(Req. 12.7)_

---

## Fase 3 — Deudas, metas, reportes avanzados, backups y pulido

### 10. Deudas con terceros

- [ ] 10.1 Modelos/migración: `debts`, `debt_payments`. _(Req. 8)_
- [ ] 10.2 CRUD de deudas (me_deben/yo_debo, vencimiento opcional, nota). _(Req. 8.1, 8.2, 8.7)_
- [ ] 10.3 Pagos parciales que generan transacción e impactan el saldo de la cuenta elegida. _(Req. 8.3, 8.4)_
- [ ] 10.4 Cálculo de pendiente/estado (pendiente/parcial/saldada) y totales por cobrar/pagar. _(Req. 8.5, 8.6)_
- [ ] 10.5 Reversión al eliminar deuda/pago. _(Req. 8.7, diseño §12.15)_
- [ ] 10.6 Frontend: página de deudas con pagos y estados. _(Req. 8.6, 10.2)_

### 11. Metas de ahorro

- [ ] 11.1 Modelos/migración: `goals`, `goal_contributions`. _(Req. 9)_
- [ ] 11.2 CRUD de metas y aportes manuales. _(Req. 9.1, 9.2, 9.5)_
- [ ] 11.3 Cálculo de progreso y marcado de completada. _(Req. 9.3, 9.4)_
- [ ] 11.4 Frontend: página de metas con progreso. _(Req. 9.3, 10.2)_

### 12. Reportes avanzados y pulido visual

- [ ] 12.1 Filtros de reportes por rango de fechas y cuenta/categoría (front + back). _(Req. 10.6)_
- [ ] 12.2 Mejoras de gráficos y adaptación móvil/desktop. _(Req. 10.3)_
- [ ] 12.3 Pulido de estética glass, microanimaciones y tema claro/oscuro. _(Req. 10.3)_
- [ ] 12.4 Accesibilidad y estados vacíos/carga/errores. _(Req. 10)_

### 13. Backups y despliegue final

- [ ] 13.1 Servicio de backup: `pg_dump` diario + compresión + retención (default 7 días). _(Req. 13.4, 13.5)_
- [ ] 13.2 Documentar y probar restauración de backup. _(Req. 13.4)_
- [ ] 13.3 Ajuste de límites de memoria por servicio y verificación en VPS 4 GB. _(Req. 13.7)_
- [ ] 13.4 Guía de despliegue Hetzner + DuckDNS + Docker Compose + BotFather. _(Req. 13.1, 13.2)_
- [ ] 13.5 Revisión de seguridad: secretos por `.env`, clave interna, HTTPS, CORS, validación de chats. _(Req. 14.1–14.6)_

---

## Notas de trazabilidad

- **Req. 1** (usuarios/acceso) → 2.3, 3.1–3.3, 6.2
- **Req. 2** (cuentas) → 2.1, 4.1, 4.2, 6.6
- **Req. 3** (movimientos) → 4.3, 6.5
- **Req. 4** (transferencias) → 4.4, 6.5
- **Req. 5** (categorías) → 2.3, 4.5
- **Req. 6** (presupuestos/alertas) → 7.1–7.6
- **Req. 7** (recurrentes) → 8.1–8.7
- **Req. 8** (deudas) → 10.1–10.6
- **Req. 9** (metas) → 11.1–11.4
- **Req. 10** (dashboard/reportes) → 4.6, 6.4, 12.1–12.4
- **Req. 11** (bot carga/consulta) → 5.3–5.6, 7.6
- **Req. 12** (bot vinculación/resúmenes) → 5.2, 9.1–9.3
- **Req. 13** (infra/backups) → 1.1–1.5, 13.1–13.4
- **Req. 14** (seguridad) → 3.1–3.3, 13.5
