# Diseño Técnico — Finanzas del Hogar

## 1. Visión general

Aplicación de finanzas para dos usuarios (Lucho y Abril) con **panel web (React)** y **bot de Telegram**, compartiendo un **backend FastAPI (Python)** y **PostgreSQL**. Todo corre en Docker sobre una VPS Hetzner de 4 GB RAM, detrás de **Caddy** (reverse proxy con HTTPS automático) y dominio **DuckDNS**. Carga 100% manual, moneda única EUR, zona horaria **Europe/Lisbon**.

### Principios de diseño

- **Simplicidad operativa**: pocos servicios, huella de memoria baja (encajar en 4 GB).
- **Un solo origen de verdad**: backend y bot comparten la misma base de datos y lógica de negocio.
- **Sin privacidad entre usuarios**: todos los datos son visibles para ambos; el "dueño" es una etiqueta.
- **Nada automático que mueva dinero sin aprobación**: los recurrentes solo se registran tras confirmación.
- **Degradación elegante**: si OpenAI falla, el bot sigue funcionando por reglas/botones.

---

## 2. Arquitectura

### 2.1 Diagrama de componentes

```
                            Internet (HTTPS)
                                   │
                          ┌────────▼─────────┐
                          │      Caddy       │  reverse proxy + TLS (DuckDNS)
                          │  finanzas.duckdns│
                          └───┬──────────┬───┘
                  /api, /  →  │          │  (estáticos SPA)
                    ┌─────────▼──┐   ┌───▼──────────┐
                    │  Backend   │   │  Frontend    │
                    │  FastAPI   │   │  React (SPA) │
                    │  (uvicorn) │   │  build Nginx │
                    └──┬─────┬───┘   └──────────────┘
        clave interna  │     │  SQLAlchemy
              ┌────────▼─┐ ┌─▼──────────────┐
              │   Bot    │ │  PostgreSQL 16 │  volumen persistente
              │ Telegram │ │                │
              │  (PTB)   │ └───────┬────────┘
              └────┬─────┘         │
                   │        ┌──────▼───────┐
        Telegram API        │ Backups cron │  pg_dump diario → /backups (VPS)
             ▲              └──────────────┘
             │
        OpenAI API (NLP, con fallback)
```

### 2.2 Servicios Docker

| Servicio    | Imagen base                     | Función                                             | Puerto interno | Notas de memoria |
|-------------|---------------------------------|-----------------------------------------------------|----------------|------------------|
| `caddy`     | `caddy:2-alpine`                | Reverse proxy + HTTPS automático (DuckDNS)          | 80/443         | ~30 MB           |
| `frontend`  | build React servido por `nginx:alpine` | SPA estática                                | 80             | ~20 MB           |
| `backend`   | `python:3.12-slim` (FastAPI)    | API REST + lógica de negocio + scheduler            | 8000           | ~150–250 MB      |
| `bot`       | `python:3.12-slim` (PTB)        | Bot de Telegram (long polling)                      | —              | ~120–200 MB      |
| `db`        | `postgres:16-alpine`            | Base de datos                                       | 5432           | ~150–300 MB      |
| `backup`    | `postgres:16-alpine` + cron     | `pg_dump` diario con retención                      | —              | mínimo           |

> El **scheduler** (APScheduler) puede vivir dentro del proceso `backend` para ahorrar un contenedor, o en el `bot` para los envíos. Decisión de implementación: **scheduler en `backend`**, que llama a un endpoint interno del `bot` o encola mensajes; el `bot` mantiene el long polling. Ver §9.

### 2.3 Enrutado del reverse proxy (Caddy)

```
finanzas.duckdns.org {
    encode gzip
    handle /api/* {
        reverse_proxy backend:8000
    }
    handle {
        reverse_proxy frontend:80        # SPA React (fallback a index.html)
    }
}
```

- `/api/*` → backend FastAPI.
- Resto → frontend (SPA con fallback a `index.html` para rutas del router).
- El **bot** usa **long polling** hacia la API de Telegram (no requiere webhook público), lo que simplifica el TLS y evita exponer puertos extra. (Alternativa webhook documentada como opción futura.)

### 2.4 Stack y versiones

| Capa            | Tecnología                    | Versión objetivo |
|-----------------|-------------------------------|------------------|
| Backend         | Python                        | 3.12             |
|                 | FastAPI                       | 0.11x            |
|                 | Uvicorn                       | 0.3x             |
|                 | SQLAlchemy                    | 2.x              |
|                 | Alembic (migraciones)         | 1.13+            |
|                 | Pydantic                      | 2.x              |
|                 | APScheduler                   | 3.x              |
|                 | openai (SDK)                  | 1.x              |
| Bot             | python-telegram-bot (PTB)     | 21.x (async)     |
| Base de datos   | PostgreSQL                    | 16               |
| Frontend        | React                         | 18               |
|                 | Vite                          | 5.x              |
|                 | React Router                  | 6.x              |
|                 | TanStack Query                | 5.x              |
|                 | Recharts (gráficos)           | 2.x              |
| Reverse proxy   | Caddy                         | 2.x              |
| Contenedores    | Docker + Docker Compose       | v2               |

---

## 3. Modelo de datos

Convenciones: todos los importes se almacenan como `NUMERIC(12,2)` en **EUR**. Todas las tablas tienen `id` (PK, `BIGSERIAL` o UUID — se usa `BIGSERIAL`), `created_at`, `updated_at` (`TIMESTAMPTZ`). El **soft delete** se implementa con `is_archived BOOLEAN DEFAULT false` (o `deleted_at TIMESTAMPTZ NULL` en entidades donde se prefiera trazabilidad). Zona horaria de referencia lógica: Europe/Lisbon (se guarda en UTC y se presenta en Lisbon).

### 3.1 Enumeraciones

```
account_type   : efectivo | banco | tarjeta_credito | billetera | cripto_estable | otros
owner_label    : lucho | abril | compartida
tx_type        : gasto | ingreso | transferencia
category_type  : gasto | ingreso
recurring_type : gasto | ingreso
recurring_status_period : pendiente | aprobado | rechazado | pospuesto
debt_type      : me_deben | yo_debo
debt_status    : pendiente | parcial | saldada
goal_status    : activa | completada
budget_period  : mensual
alert_kind     : umbral_80 | umbral_100
```

### 3.2 Tabla `users`

| Campo        | Tipo             | Restricciones                     | Descripción                       |
|--------------|------------------|-----------------------------------|-----------------------------------|
| id           | BIGSERIAL        | PK                                | Identificador                     |
| key          | VARCHAR(20)      | UNIQUE, NOT NULL                  | `lucho` / `abril`                 |
| display_name | VARCHAR(50)      | NOT NULL                          | "Lucho" / "Abril"                 |
| telegram_chat_id | BIGINT       | NULL, UNIQUE                      | Chat vinculado (nullable)         |
| created_at   | TIMESTAMPTZ      | NOT NULL DEFAULT now()            |                                   |
| updated_at   | TIMESTAMPTZ      | NOT NULL DEFAULT now()            |                                   |

Seed inicial: dos filas (`lucho`, `abril`) tomando `display_name` de env `USER_1_NAME` / `USER_2_NAME` (defaults "Lucho" / "Abril").

### 3.3 Tabla `accounts`

| Campo         | Tipo           | Restricciones                    | Descripción                         |
|---------------|----------------|----------------------------------|-------------------------------------|
| id            | BIGSERIAL      | PK                               |                                     |
| name          | VARCHAR(80)    | NOT NULL                         | Nombre de la cuenta                 |
| type          | account_type   | NOT NULL                         | Tipo de cuenta                      |
| owner_label   | owner_label    | NOT NULL                         | Etiqueta organizativa (no restringe)|
| initial_balance | NUMERIC(12,2)| NOT NULL DEFAULT 0               | Saldo inicial en EUR                |
| color         | VARCHAR(9)     | NULL                             | Color para UI                       |
| icon          | VARCHAR(40)    | NULL                             | Ícono para UI                       |
| is_archived   | BOOLEAN        | NOT NULL DEFAULT false           | Soft delete                         |
| created_at    | TIMESTAMPTZ    | NOT NULL DEFAULT now()           |                                     |
| updated_at    | TIMESTAMPTZ    | NOT NULL DEFAULT now()           |                                     |

> **Cripto-estable**: no hay campo de cotización; el saldo se maneja en EUR igual que el resto. El tipo `cripto_estable` es solo clasificatorio.

### 3.4 Tabla `categories`

| Campo        | Tipo          | Restricciones                              | Descripción                    |
|--------------|---------------|--------------------------------------------|--------------------------------|
| id           | BIGSERIAL     | PK                                         |                                |
| name         | VARCHAR(60)   | NOT NULL                                   | Nombre                         |
| type         | category_type | NOT NULL                                   | gasto / ingreso                |
| parent_id    | BIGINT        | NULL, FK → categories.id                   | NULL = categoría grande        |
| color        | VARCHAR(9)    | NULL                                       |                                |
| icon         | VARCHAR(40)   | NULL                                       |                                |
| is_archived  | BOOLEAN       | NOT NULL DEFAULT false                     | Soft delete                    |
| is_system    | BOOLEAN       | NOT NULL DEFAULT false                     | Marca las predefinidas         |
| created_at   | TIMESTAMPTZ   | NOT NULL DEFAULT now()                     |                                |
| updated_at   | TIMESTAMPTZ   | NOT NULL DEFAULT now()                     |                                |

- Jerarquía de **dos niveles**: `parent_id NULL` = categoría grande; `parent_id` set = subcategoría.
- Restricción lógica: una subcategoría hereda el `type` de su padre.

### 3.5 Tabla `transactions`

| Campo          | Tipo         | Restricciones                                   | Descripción                                   |
|----------------|--------------|-------------------------------------------------|-----------------------------------------------|
| id             | BIGSERIAL    | PK                                              |                                               |
| type           | tx_type      | NOT NULL                                        | gasto / ingreso / transferencia               |
| amount         | NUMERIC(12,2)| NOT NULL, CHECK > 0                             | Importe (positivo siempre)                    |
| account_id     | BIGINT       | FK → accounts.id, NOT NULL                      | Cuenta principal (origen en transferencia)    |
| dest_account_id| BIGINT       | FK → accounts.id, NULL                          | Solo transferencias (destino)                 |
| category_id    | BIGINT       | FK → categories.id, NULL                        | NULL en transferencias                        |
| user_id        | BIGINT       | FK → users.id, NOT NULL                         | Quién lo creó                                 |
| occurred_on    | DATE         | NOT NULL                                        | Fecha del movimiento                          |
| note           | VARCHAR(255) | NULL                                            | Nota                                          |
| source         | VARCHAR(20)  | NOT NULL DEFAULT 'web'                          | web / bot / recurrente / deuda                |
| recurring_id   | BIGINT       | FK → recurring_items.id, NULL                   | Si vino de un recurrente aprobado             |
| debt_payment_id| BIGINT       | FK → debt_payments.id, NULL                     | Si es el movimiento de un pago de deuda       |
| is_archived    | BOOLEAN      | NOT NULL DEFAULT false                          | Soft delete                                   |
| created_at     | TIMESTAMPTZ  | NOT NULL DEFAULT now()                          |                                               |
| updated_at     | TIMESTAMPTZ  | NOT NULL DEFAULT now()                          |                                               |

Reglas de integridad:
- `type = transferencia` ⇒ `dest_account_id NOT NULL`, `dest_account_id <> account_id`, `category_id NULL`.
- `type IN (gasto, ingreso)` ⇒ `dest_account_id NULL`.
- Índices: `(occurred_on)`, `(account_id)`, `(category_id)`, `(type)`, `(is_archived)`.

### 3.6 Tabla `budgets`

| Campo         | Tipo          | Restricciones                       | Descripción                              |
|---------------|---------------|-------------------------------------|------------------------------------------|
| id            | BIGSERIAL     | PK                                  |                                          |
| category_id   | BIGINT        | FK → categories.id, NOT NULL        | Categoría **grande** (parent_id NULL)    |
| limit_amount  | NUMERIC(12,2) | NOT NULL, CHECK > 0                 | Límite mensual                           |
| period        | budget_period | NOT NULL DEFAULT 'mensual'          |                                          |
| is_archived   | BOOLEAN       | NOT NULL DEFAULT false              |                                          |
| created_at    | TIMESTAMPTZ   | NOT NULL DEFAULT now()              |                                          |
| updated_at    | TIMESTAMPTZ   | NOT NULL DEFAULT now()              |                                          |

### 3.7 Tabla `budget_assignees` (N:M presupuesto ↔ usuarios destinatarios de alertas)

| Campo       | Tipo    | Restricciones                          |
|-------------|---------|----------------------------------------|
| budget_id   | BIGINT  | FK → budgets.id, NOT NULL              |
| user_id     | BIGINT  | FK → users.id, NOT NULL                |
| PK compuesta| (budget_id, user_id)                             |

### 3.8 Tabla `budget_alerts` (control de una alerta por umbral por mes)

| Campo        | Tipo        | Restricciones                                  | Descripción                        |
|--------------|-------------|------------------------------------------------|------------------------------------|
| id           | BIGSERIAL   | PK                                             |                                    |
| budget_id    | BIGINT      | FK → budgets.id, NOT NULL                      |                                    |
| period_ym    | CHAR(7)     | NOT NULL                                       | "YYYY-MM"                          |
| kind         | alert_kind  | NOT NULL                                       | umbral_80 / umbral_100             |
| sent_at      | TIMESTAMPTZ | NOT NULL DEFAULT now()                         |                                    |
| UNIQUE       | (budget_id, period_ym, kind)                                 | Evita reenvíos                     |

### 3.9 Tabla `recurring_items`

| Campo         | Tipo           | Restricciones                    | Descripción                        |
|---------------|----------------|----------------------------------|------------------------------------|
| id            | BIGSERIAL      | PK                               |                                    |
| name          | VARCHAR(80)    | NOT NULL                         | Ej. "Alquiler", "Netflix"          |
| type          | recurring_type | NOT NULL                         | gasto / ingreso                    |
| amount        | NUMERIC(12,2)  | NOT NULL, CHECK > 0              |                                    |
| account_id    | BIGINT         | FK → accounts.id, NOT NULL       |                                    |
| category_id   | BIGINT         | FK → categories.id, NOT NULL     |                                    |
| day_of_month  | SMALLINT       | NOT NULL, CHECK 1..31            | Día de vencimiento                 |
| is_active     | BOOLEAN        | NOT NULL DEFAULT true            |                                    |
| is_archived   | BOOLEAN        | NOT NULL DEFAULT false           |                                    |
| created_at    | TIMESTAMPTZ    | NOT NULL DEFAULT now()           |                                    |
| updated_at    | TIMESTAMPTZ    | NOT NULL DEFAULT now()           |                                    |

### 3.10 Tabla `recurring_occurrences` (estado por período)

| Campo            | Tipo                     | Restricciones                          | Descripción                                  |
|------------------|--------------------------|----------------------------------------|----------------------------------------------|
| id               | BIGSERIAL                | PK                                     |                                              |
| recurring_id     | BIGINT                   | FK → recurring_items.id, NOT NULL      |                                              |
| period_ym        | CHAR(7)                  | NOT NULL                               | "YYYY-MM"                                     |
| due_date         | DATE                     | NOT NULL                               | Fecha efectiva de vencimiento (ajustada)     |
| next_prompt_date | DATE                     | NOT NULL                               | Próximo día a preguntar (posponer suma 1 día)|
| status           | recurring_status_period  | NOT NULL DEFAULT 'pendiente'           |                                              |
| transaction_id   | BIGINT                   | FK → transactions.id, NULL             | Movimiento generado si se aprobó             |
| resolved_by      | BIGINT                   | FK → users.id, NULL                    | Quién resolvió                               |
| resolved_at      | TIMESTAMPTZ              | NULL                                   |                                              |
| UNIQUE           | (recurring_id, period_ym)                                         | Una ocurrencia por período                   |

### 3.11 Tabla `debts`

| Campo         | Tipo         | Restricciones                    | Descripción                           |
|---------------|--------------|----------------------------------|---------------------------------------|
| id            | BIGSERIAL    | PK                               |                                       |
| counterparty  | VARCHAR(80)  | NOT NULL                         | Nombre del tercero                    |
| type          | debt_type    | NOT NULL                         | me_deben / yo_debo                    |
| total_amount  | NUMERIC(12,2)| NOT NULL, CHECK > 0             | Importe total                         |
| due_date      | DATE         | NULL                             | Vencimiento opcional                  |
| status        | debt_status  | NOT NULL DEFAULT 'pendiente'     | pendiente / parcial / saldada         |
| note          | VARCHAR(255) | NULL                             |                                       |
| is_archived   | BOOLEAN      | NOT NULL DEFAULT false           |                                       |
| created_at    | TIMESTAMPTZ  | NOT NULL DEFAULT now()           |                                       |
| updated_at    | TIMESTAMPTZ  | NOT NULL DEFAULT now()           |                                       |

### 3.12 Tabla `debt_payments`

| Campo         | Tipo         | Restricciones                    | Descripción                                  |
|---------------|--------------|----------------------------------|----------------------------------------------|
| id            | BIGSERIAL    | PK                               |                                              |
| debt_id       | BIGINT       | FK → debts.id, NOT NULL          |                                              |
| amount        | NUMERIC(12,2)| NOT NULL, CHECK > 0             | Importe del pago (parcial o total)           |
| account_id    | BIGINT       | FK → accounts.id, NOT NULL       | Cuenta que paga (yo_debo) o cobra (me_deben) |
| paid_on       | DATE         | NOT NULL                         |                                              |
| transaction_id| BIGINT       | FK → transactions.id, NULL       | Movimiento que impacta el saldo              |
| created_at    | TIMESTAMPTZ  | NOT NULL DEFAULT now()           |                                              |

> Al registrar un pago se genera una `transaction`: para `yo_debo` un **gasto** (o transferencia de salida) desde `account_id`; para `me_deben` un **ingreso** hacia `account_id`. La categoría puede ser una del sistema tipo "Deudas".

### 3.13 Tabla `goals`

| Campo         | Tipo         | Restricciones                    | Descripción                     |
|---------------|--------------|----------------------------------|---------------------------------|
| id            | BIGSERIAL    | PK                               |                                 |
| name          | VARCHAR(80)  | NOT NULL                         |                                 |
| target_amount | NUMERIC(12,2)| NOT NULL, CHECK > 0             | Objetivo                        |
| deadline      | DATE         | NULL                             | Fecha límite opcional           |
| status        | goal_status  | NOT NULL DEFAULT 'activa'        | activa / completada             |
| is_archived   | BOOLEAN      | NOT NULL DEFAULT false           |                                 |
| created_at    | TIMESTAMPTZ  | NOT NULL DEFAULT now()           |                                 |
| updated_at    | TIMESTAMPTZ  | NOT NULL DEFAULT now()           |                                 |

### 3.14 Tabla `goal_contributions`

| Campo        | Tipo         | Restricciones                   | Descripción      |
|--------------|--------------|---------------------------------|------------------|
| id           | BIGSERIAL    | PK                              |                  |
| goal_id      | BIGINT       | FK → goals.id, NOT NULL         |                  |
| amount       | NUMERIC(12,2)| NOT NULL, CHECK > 0            | Aporte manual    |
| contributed_on | DATE       | NOT NULL                        |                  |
| user_id      | BIGINT       | FK → users.id, NULL             | Quién aportó     |
| created_at   | TIMESTAMPTZ  | NOT NULL DEFAULT now()          |                  |

### 3.15 Tabla `authorized_devices` (opcional, para el PIN de sitio)

| Campo        | Tipo         | Restricciones          | Descripción                                  |
|--------------|--------------|------------------------|----------------------------------------------|
| id           | BIGSERIAL    | PK                     |                                              |
| device_token | VARCHAR(64)  | UNIQUE, NOT NULL       | Token generado tras validar el PIN           |
| label        | VARCHAR(80)  | NULL                   | Descripción opcional                         |
| created_at   | TIMESTAMPTZ  | NOT NULL DEFAULT now() |                                              |

> Alternativa simple sin tabla: firmar un cookie/JWT "pin_ok" al validar el PIN. Se elige **JWT firmado** para no tocar DB en cada request; la tabla queda como opción para revocación.

### 3.16 Catálogo inicial de categorías (seed, editable)

**Gasto:**
- **Comida**: Restaurante, Súper, Cafetería, Delivery
- **Transporte**: Combustible, Transporte público, Taxi/VTC, Estacionamiento
- **Hogar**: Alquiler, Servicios (luz/agua/gas), Internet/Teléfono, Mantenimiento
- **Salud**: Farmacia, Médico, Seguro
- **Ocio**: Suscripciones, Salidas, Viajes, Hobbies
- **Compras**: Ropa, Tecnología, Regalos
- **Personal**: Cuidado personal, Educación
- **Mascotas**: Comida mascota, Veterinario
- **Deudas**: Pago de deuda
- **Otros gastos**: Varios

**Ingreso:**
- **Sueldo**: Salario, Extra
- **Ingresos varios**: Reembolsos, Regalos recibidos, Ventas
- **Cobro de deuda**: Cobro de deuda

---

## 4. Reglas de negocio y cálculos

### 4.1 Saldo de una cuenta

```
saldo(cuenta) = initial_balance
              + Σ ingresos (account_id = cuenta, no archivados)
              - Σ gastos   (account_id = cuenta, no archivados)
              - Σ transferencias salientes (account_id = cuenta)
              + Σ transferencias entrantes (dest_account_id = cuenta)
```

- Solo se consideran movimientos con `is_archived = false`.
- **Saldo total** del hogar = suma de `saldo(cuenta)` de todas las cuentas no archivadas.

### 4.2 Transferencias

- Se modela como **un único registro** en `transactions` con `type=transferencia`, `account_id` (origen) y `dest_account_id` (destino). Esto permite reversión atómica.
- No afecta gasto/ingreso ni presupuestos.
- Eliminar/archivar la transferencia revierte el efecto en ambas cuentas por el propio cálculo de saldo (al no contarse el registro archivado).

### 4.3 Gastado de un presupuesto (con subcategorías)

```
gastado(presupuesto, mes) = Σ amount de transactions
   donde type = gasto
     y is_archived = false
     y occurred_on dentro del mes (Europe/Lisbon)
     y category_id ∈ { categoría grande del presupuesto } ∪ { sus subcategorías }
```

- `restante = limit_amount - gastado` ; `porcentaje = gastado / limit_amount * 100`.
- Presupuestos aplican **solo a gasto**.

### 4.4 Alertas de presupuesto (80% / 100%)

- Un job periódico (o trigger tras cada gasto) evalúa cada presupuesto activo.
- Si `porcentaje >= 80` y no existe `budget_alerts (budget_id, period_ym, umbral_80)` ⇒ enviar alerta a **usuarios asignados** (`budget_assignees`) y registrar la fila.
- Si `porcentaje >= 100` y no existe fila `umbral_100` ⇒ enviar alerta de superación y registrar.
- Al cambiar de mes, `period_ym` cambia y las alertas se vuelven a habilitar naturalmente.

### 4.5 Próximo vencimiento de recurrentes

Para el mes en curso (`YYYY-MM`), la **fecha efectiva de vencimiento** es:

```
due_date = min(day_of_month, últimoDíaDelMes(YYYY-MM))
```

- Si `day_of_month > días del mes` (ej. 31 en febrero) ⇒ se usa el **último día del mes**.
- Al comenzar el período o al llegar `due_date`, se crea/consulta la `recurring_occurrence` con `status=pendiente` y `next_prompt_date = due_date`.
- **Posponer** ⇒ `next_prompt_date = next_prompt_date + 1 día`, `status=pospuesto`, se vuelve a preguntar.
- **Sin respuesta** ⇒ el job del día siguiente vuelve a enviar (mientras `status ∈ {pendiente, pospuesto}` y ya pasó `next_prompt_date`).
- **Aprobar** ⇒ crear `transaction` (afecta saldo), `status=aprobado`, guardar `transaction_id`.
- **Rechazar** ⇒ `status=rechazado`, sin transacción.
- Una vez `aprobado`/`rechazado`, no se vuelve a recordar en ese período.

### 4.6 Deudas y pagos

- `pagado(deuda) = Σ amount de debt_payments`.
- `pendiente(deuda) = total_amount - pagado`.
- `status`: `pendiente` (pagado=0), `parcial` (0 < pagado < total), `saldada` (pagado >= total).
- Cada pago crea una `transaction` que impacta el saldo de `account_id`:
  - `yo_debo` ⇒ **gasto** (sale dinero).
  - `me_deben` ⇒ **ingreso** (entra dinero).
- Totales del panel: `total_por_cobrar = Σ pendiente(me_deben)`, `total_por_pagar = Σ pendiente(yo_debo)`.

### 4.7 Progreso de metas

```
acumulado(meta) = Σ amount de goal_contributions
progreso(meta)  = acumulado / target_amount * 100
```

- Si `acumulado >= target_amount` ⇒ `status = completada`.

### 4.8 Borrado seguro (soft delete)

- Entidades usan `is_archived` (o `deleted_at`) en lugar de borrado físico.
- Al archivar cuentas/categorías se conserva el histórico y se excluyen de selección.
- Al archivar transacciones/pagos se recalculan los saldos (por exclusión en las queries).
- El borrado físico solo se permite vía mantenimiento manual (no expuesto en la UI normal).

---

## 5. Diseño de la API REST

- Prefijo: `/api`.
- Autenticación por **headers**:
  - `X-Site-Pin-Token`: JWT emitido tras validar el PIN de sitio (si el PIN está activo).
  - `X-User-Key`: `lucho` | `abril` (usuario activo; sesión persistente en JWT del cliente).
  - Comunicación interna backend↔bot: `X-Internal-Key: <INTERNAL_API_KEY>` (el bot puede operar en nombre de un usuario indicando `X-User-Key`).
- Respuestas en JSON, importes numéricos (el formateo `1.234,56 €` se hace en el frontend/bot).
- Errores con formato `{ "detail": "mensaje" }` y códigos HTTP estándar.

### 5.1 Autenticación / sesión

| Método | Ruta                     | Auth            | Descripción                                             |
|--------|--------------------------|-----------------|---------------------------------------------------------|
| POST   | `/api/auth/pin`          | pública         | Verifica PIN de sitio; devuelve token de dispositivo    |
| GET    | `/api/auth/config`       | pública         | Indica si el PIN está activo (para la UI)               |
| GET    | `/api/users`             | pin             | Lista los 2 usuarios                                     |
| POST   | `/api/auth/select-user`  | pin             | Selecciona usuario activo; devuelve sesión              |

### 5.2 Cuentas

| Método | Ruta                     | Auth      | Descripción                    |
|--------|--------------------------|-----------|--------------------------------|
| GET    | `/api/accounts`          | pin+user  | Lista cuentas (con saldo)      |
| POST   | `/api/accounts`          | pin+user  | Crea cuenta                    |
| GET    | `/api/accounts/{id}`     | pin+user  | Detalle + saldo                |
| PUT    | `/api/accounts/{id}`     | pin+user  | Edita cuenta                   |
| DELETE | `/api/accounts/{id}`     | pin+user  | Archiva (soft delete)          |

### 5.3 Movimientos

| Método | Ruta                        | Auth      | Descripción                                  |
|--------|-----------------------------|-----------|----------------------------------------------|
| GET    | `/api/transactions`         | pin+user  | Lista con filtros (fecha, cuenta, cat, tipo) |
| POST   | `/api/transactions`         | pin+user  | Crea gasto/ingreso                           |
| POST   | `/api/transactions/transfer`| pin+user  | Crea transferencia                           |
| GET    | `/api/transactions/{id}`    | pin+user  | Detalle                                      |
| PUT    | `/api/transactions/{id}`    | pin+user  | Edita                                        |
| DELETE | `/api/transactions/{id}`    | pin+user  | Archiva                                      |

### 5.4 Categorías

| Método | Ruta                    | Auth      | Descripción                       |
|--------|-------------------------|-----------|-----------------------------------|
| GET    | `/api/categories`       | pin+user  | Árbol de categorías/subcategorías |
| POST   | `/api/categories`       | pin+user  | Crea categoría/subcategoría       |
| PUT    | `/api/categories/{id}`  | pin+user  | Edita                             |
| DELETE | `/api/categories/{id}`  | pin+user  | Archiva                           |

### 5.5 Presupuestos

| Método | Ruta                       | Auth      | Descripción                                 |
|--------|----------------------------|-----------|---------------------------------------------|
| GET    | `/api/budgets`             | pin+user  | Lista con gastado/restante/% del mes        |
| POST   | `/api/budgets`             | pin+user  | Crea presupuesto (con asignados)            |
| PUT    | `/api/budgets/{id}`        | pin+user  | Edita                                       |
| DELETE | `/api/budgets/{id}`        | pin+user  | Archiva                                     |

### 5.6 Recurrentes

| Método | Ruta                                   | Auth        | Descripción                            |
|--------|----------------------------------------|-------------|----------------------------------------|
| GET    | `/api/recurring`                       | pin+user    | Lista recurrentes                      |
| POST   | `/api/recurring`                       | pin+user    | Crea recurrente                        |
| PUT    | `/api/recurring/{id}`                  | pin+user    | Edita                                  |
| DELETE | `/api/recurring/{id}`                  | pin+user    | Archiva                                |
| GET    | `/api/recurring/occurrences/pending`   | interno     | Ocurrencias pendientes (para el bot)   |
| POST   | `/api/recurring/occurrences/{id}/approve` | interno  | Aprueba (crea transacción)             |
| POST   | `/api/recurring/occurrences/{id}/reject`  | interno  | Rechaza                                |
| POST   | `/api/recurring/occurrences/{id}/postpone`| interno  | Pospone +1 día                         |

### 5.7 Deudas

| Método | Ruta                          | Auth      | Descripción                    |
|--------|-------------------------------|-----------|--------------------------------|
| GET    | `/api/debts`                  | pin+user  | Lista con pendiente/estado     |
| POST   | `/api/debts`                  | pin+user  | Crea deuda                     |
| PUT    | `/api/debts/{id}`             | pin+user  | Edita                          |
| DELETE | `/api/debts/{id}`             | pin+user  | Archiva                        |
| POST   | `/api/debts/{id}/payments`    | pin+user  | Registra pago (impacta saldo)  |
| DELETE | `/api/debts/{id}/payments/{pid}` | pin+user | Elimina pago (revierte saldo) |

### 5.8 Metas

| Método | Ruta                              | Auth      | Descripción              |
|--------|-----------------------------------|-----------|--------------------------|
| GET    | `/api/goals`                      | pin+user  | Lista con progreso       |
| POST   | `/api/goals`                      | pin+user  | Crea meta                |
| PUT    | `/api/goals/{id}`                 | pin+user  | Edita                    |
| DELETE | `/api/goals/{id}`                 | pin+user  | Archiva                  |
| POST   | `/api/goals/{id}/contributions`   | pin+user  | Registra aporte          |
| DELETE | `/api/goals/{id}/contributions/{cid}` | pin+user | Elimina aporte        |

### 5.9 Dashboard / reportes

| Método | Ruta                              | Auth      | Descripción                                   |
|--------|-----------------------------------|-----------|-----------------------------------------------|
| GET    | `/api/dashboard/summary`          | pin+user  | Saldo total, gasto/ingreso del mes            |
| GET    | `/api/reports/by-category`        | pin+user  | Gasto por categoría (rango de fechas)         |
| GET    | `/api/reports/monthly-evolution`  | pin+user  | Evolución mensual gasto/ingreso               |
| GET    | `/api/reports/recent`             | pin+user  | Últimos movimientos                           |

### 5.10 Endpoints internos para el bot

| Método | Ruta                       | Auth     | Descripción                                       |
|--------|----------------------------|----------|---------------------------------------------------|
| POST   | `/api/bot/link`            | interno  | Vincula chat_id ↔ usuario                         |
| GET    | `/api/bot/resolve/{chat}`  | interno  | Resuelve usuario por chat_id                      |
| POST   | `/api/bot/quick-tx`        | interno  | Alta rápida de movimiento (usado por el bot)      |
| GET    | `/api/bot/balances`        | interno  | Saldos para consultas del bot                     |

---

## 6. Seguridad

- **PIN de sitio (4 dígitos)**: `SITE_ACCESS_PIN`. Si está vacío ⇒ desactivado. Al validar por `POST /api/auth/pin`, se emite un **JWT de dispositivo** (`pin_ok`) de larga duración que el frontend guarda; se envía en `X-Site-Pin-Token`. Intentos fallidos se registran en log.
- **Sesión de usuario**: tras `select-user`, el frontend guarda un JWT (`user_key`) de ~30 días; se envía en `X-User-Key`/cookie. No hay contraseña por usuario (por decisión de diseño).
- **Clave interna backend↔bot**: `INTERNAL_API_KEY`. El bot la envía en `X-Internal-Key`. Endpoints `/api/bot/*` y `/api/recurring/occurrences/*` exigen esta clave.
- **Secretos por `.env`**: token de Telegram, API key de OpenAI, PIN, clave interna, credenciales de DB, secreto JWT.
- **HTTPS**: todo el tráfico externo pasa por Caddy con TLS automático.
- **Validación de chats**: el bot solo opera si el `chat_id` está vinculado a Lucho o Abril.
- **CORS**: restringido al dominio del panel.

---

## 7. Diseño del bot de Telegram

### 7.1 Vinculación

1. Primer mensaje / `/start` de un chat no vinculado ⇒ el bot pregunta "¿Quién sos?" con botones **Lucho** / **Abril**.
2. Al elegir, llama a `POST /api/bot/link` (guarda `telegram_chat_id` en `users`).
3. Chats ya vinculados se resuelven con `GET /api/bot/resolve/{chat}`.
4. Comando `/vincular` permite re-vincular.

### 7.2 Flujo de lenguaje natural (NLP) con OpenAI + fallback

```
mensaje de texto libre
      │
      ▼
┌─────────────────────┐   ok    ┌──────────────────────────────┐
│ Llamada a OpenAI     ├────────►│ JSON: {tipo, importe, cat,   │
│ (gpt-5.4-nano, env)  │         │  cuenta, fecha, nota}         │
│ con function/JSON    │         └───────────────┬──────────────┘
└─────────┬───────────┘                          │
   error/timeout                                 ▼
          │                          ┌──────────────────────────┐
          ▼                          │ Tarjeta de confirmación   │
┌──────────────────────┐            │ (Sí guardar / Editar / ❌) │
│ Fallback por reglas:  │───────────►└──────────────────────────┘
│ regex importe + keywords                 │ Sí
│ para categoría/tipo    │                 ▼
│ (o flujo por botones)  │        POST /api/bot/quick-tx
└──────────────────────┘
```

- **Modelo OpenAI**: configurable en `OPENAI_MODEL` (valor solicitado: `gpt-5.4-nano`). Se usa salida estructurada (JSON) con un prompt que fija categorías/cuentas disponibles.
- **Fallback (sin OpenAI)**: parser por reglas que detecta el importe con regex (`\d+([.,]\d+)?`), el tipo por palabras clave ("gasté/pagué" ⇒ gasto, "cobré/ingresé" ⇒ ingreso) y sugiere categoría por palabras clave; si no alcanza, ofrece **flujo por botones** paso a paso (tipo → importe → cuenta → categoría). El bot siempre queda operativo.
- **Confirmación obligatoria**: nunca registra sin que el usuario confirme la tarjeta.

### 7.3 Tarjeta de confirmación y callbacks

- Mensaje con resumen: tipo, importe formateado `1.234,56 €`, cuenta, categoría, fecha, nota.
- Botones inline: **✅ Guardar**, **✏️ Editar**, **❌ Cancelar**.
- `callback_data` compacto (ej. `tx:confirm:<uuid_temporal>`), con estado temporal en memoria/DB.

### 7.4 Comandos

| Comando         | Acción                                                        |
|-----------------|---------------------------------------------------------------|
| `/start`        | Vinculación / menú principal                                  |
| `/gasto`        | Alta de gasto por flujo estructurado                          |
| `/ingreso`      | Alta de ingreso                                               |
| `/transferencia`| Transferencia entre cuentas                                   |
| `/saldos`       | Muestra saldos por cuenta y total                             |
| `/mes`          | Gasto e ingreso del mes en curso                              |
| `/presupuesto`  | Presupuesto restante por categoría                            |
| `/vincular`     | Re-vincular chat                                              |
| `/ayuda`        | Lista de comandos                                             |

### 7.5 Tarjeta de recurrente (aprobación)

- Enviada a **ambos** usuarios el día del vencimiento.
- Contenido: nombre, importe, cuenta, categoría, fecha.
- Botones: **✅ Sí**, **❌ No**, **🕑 Posponer**.
- Callbacks llaman a los endpoints internos `approve` / `reject` / `postpone`.
- Anti-doble-registro: si un usuario ya resolvió, al pulsar el otro se informa "Ya fue resuelto".

---

## 8. Trabajos automáticos / scheduler (APScheduler, TZ Europe/Lisbon)

| Job                          | Cadencia                          | Acción                                                                 |
|------------------------------|-----------------------------------|------------------------------------------------------------------------|
| Recordatorios de recurrentes | Diario 09:00                      | Crea/consulta ocurrencias del período; envía tarjetas a ambos si `due_date <= hoy` y `next_prompt_date <= hoy` y `status ∈ {pendiente,pospuesto}` |
| Evaluación de presupuestos   | Cada hora (y/o tras cada gasto)   | Calcula % de cada presupuesto; envía alertas 80/100 a asignados (una vez por mes) |
| Resumen semanal              | Lunes 09:00                       | Envía a ambos el resumen de la semana anterior                         |
| Resumen mensual              | Día 1, 09:00                      | Envía a ambos el resumen del mes anterior                              |
| Backup DB                    | Diario (ver §11)                  | `pg_dump` + rotación por retención                                     |

- El scheduler vive en el proceso `backend`. Para los envíos por Telegram, el backend usa la **Bot API** (token) directamente o encola al servicio `bot` vía un endpoint interno. Decisión: el backend llama a la Bot API con el token para envíos programados, y el `bot` maneja las interacciones entrantes (long polling). Ambos comparten `TELEGRAM_BOT_TOKEN`.

---

## 9. Diseño del frontend (React)

### 9.1 Rutas / páginas

| Ruta            | Página                                                         |
|-----------------|----------------------------------------------------------------|
| `/pin`          | Ingreso del PIN de sitio (si activo)                           |
| `/login`        | Selección de usuario (Lucho / Abril)                           |
| `/`             | Dashboard (gráficos + resumen)                                 |
| `/movimientos`  | Lista/filtros + alta de movimientos y transferencias          |
| `/presupuestos` | Presupuestos con progreso                                      |
| `/cuentas`      | Cuentas y saldos                                               |
| `/deudas`       | Deudas por cobrar/pagar + pagos                               |
| `/metas`        | Metas y aportes                                                |
| `/categorias`   | Gestión de categorías (opcional en menú secundario)           |
| `/recurrentes`  | Gestión de recurrentes                                         |

### 9.2 Componentes clave

- `GlassCard`, `GlassPanel`, `GlassModal` (base del sistema visual).
- `AmountText` (formateo `1.234,56 €`), `AmountInput`.
- `AccountSelect`, `CategorySelect` (árbol), `DatePicker`.
- Gráficos: `BalanceDonut`, `SpendByCategoryBar`, `MonthlyEvolutionLine`, `RecentList` (Recharts).
- `TransactionForm`, `TransferForm`, `BudgetCard`, `DebtCard`, `GoalCard`, `RecurringCard`.
- `BottomNav` (móvil) + `Sidebar` (desktop).

### 9.3 Estado y datos

- **TanStack Query** para fetching/caché/invalidación (refresco del dashboard tras mutaciones ⇒ Req. 10.5).
- Estado global mínimo (usuario activo, tema) con Context o Zustand.
- Cliente HTTP con interceptores que agregan `X-Site-Pin-Token` y `X-User-Key`.

### 9.4 Estética "Apple liquid glass"

- Glassmorphism: paneles translúcidos (`backdrop-filter: blur`), bordes suaves, sombras difusas, esquinas redondeadas.
- **Tema claro/oscuro** con toggle y detección de preferencia del sistema.
- Tipografía y espaciado generosos; microanimaciones sutiles.
- Variables CSS/tokens para colores de acento por categoría.

### 9.5 Responsive / mobile-first

- Diseño **mobile-first**: navegación inferior en móvil, formularios grandes y accesibles para carga rápida.
- En desktop: sidebar + layout de dos columnas para estadísticas.
- Gráficos adaptables (se simplifican en pantallas chicas).

### 9.6 Internacionalización

- Todo en **español**; formato numérico/moneda `es` con símbolo `€` y separadores `1.234,56 €`.
- Fechas en formato local (dd/mm/aaaa), zona Europe/Lisbon.

---

## 10. Variables de entorno

| Variable                | Servicio        | Descripción                                                   | Ejemplo / default                  |
|-------------------------|-----------------|---------------------------------------------------------------|------------------------------------|
| `POSTGRES_USER`         | db/backend      | Usuario de PostgreSQL                                         | `finanzas`                         |
| `POSTGRES_PASSWORD`     | db/backend      | Contraseña de PostgreSQL                                     | (secreto)                          |
| `POSTGRES_DB`           | db/backend      | Nombre de la base                                            | `finanzas`                         |
| `DATABASE_URL`          | backend/bot     | Cadena de conexión                                           | `postgresql+psycopg://...`         |
| `SITE_ACCESS_PIN`       | backend/frontend| PIN de 4 dígitos del sitio (vacío = desactivado)             | `1234` / vacío                     |
| `JWT_SECRET`            | backend         | Secreto para firmar tokens de dispositivo/usuario            | (secreto)                          |
| `SESSION_DAYS`          | backend         | Duración de sesión de usuario                                | `30`                               |
| `INTERNAL_API_KEY`      | backend/bot     | Clave interna backend↔bot                                    | (secreto)                          |
| `TELEGRAM_BOT_TOKEN`    | bot/backend     | Token del bot de Telegram                                    | (secreto)                          |
| `OPENAI_API_KEY`        | bot             | Clave de OpenAI                                              | (secreto)                          |
| `OPENAI_MODEL`          | bot             | Modelo a usar                                                | `gpt-5.4-nano`                     |
| `OPENAI_ENABLED`        | bot             | Habilita/deshabilita NLP (fallback si off)                  | `true`                             |
| `USER_1_NAME`           | backend         | Nombre del usuario 1                                         | `Lucho`                            |
| `USER_2_NAME`           | backend         | Nombre del usuario 2                                         | `Abril`                            |
| `TIMEZONE`              | backend/bot     | Zona horaria                                                 | `Europe/Lisbon`                    |
| `CURRENCY`              | backend/frontend| Moneda                                                       | `EUR`                              |
| `DUCKDNS_DOMAIN`        | caddy           | Dominio DuckDNS                                              | `finanzas.duckdns.org`             |
| `DUCKDNS_TOKEN`         | caddy           | Token DuckDNS (para challenge DNS si aplica)                 | (secreto)                          |
| `ACME_EMAIL`            | caddy           | Email para certificados                                     | `yo@correo.com`                    |
| `BACKUP_RETENTION_DAYS` | backup          | Retención de backups en días                                | `7`                                |
| `BACKUP_CRON`           | backup          | Cron del backup diario                                      | `0 3 * * *`                        |
| `VITE_API_BASE_URL`     | frontend        | Base de la API                                              | `/api`                             |
| `SUMMARY_WEEKLY_CRON`   | backend         | Cron resumen semanal                                        | `0 9 * * 1`                        |
| `SUMMARY_MONTHLY_CRON`  | backend         | Cron resumen mensual                                        | `0 9 1 * *`                        |
| `RECURRING_CHECK_CRON`  | backend         | Cron de recordatorios de recurrentes                        | `0 9 * * *`                        |

---

## 11. Backups y despliegue

### 11.1 Backups

- Servicio `backup` (imagen postgres + cron) ejecuta `pg_dump` diario según `BACKUP_CRON` (default 03:00).
- Archivos comprimidos en volumen `/backups` de la VPS, nombre `finanzas_YYYYMMDD_HHMM.sql.gz`.
- **Retención**: borra backups con antigüedad mayor a `BACKUP_RETENTION_DAYS` (default **7**).
- Documentar el comando de **restore** (`gunzip | psql`).

### 11.2 Guía de despliegue (Hetzner + DuckDNS + Docker Compose)

1. Provisionar VPS Hetzner (Ubuntu, 4 GB), instalar Docker + Compose.
2. Configurar **DuckDNS**: crear subdominio y apuntar a la IP de la VPS (o usar token DNS con Caddy).
3. Clonar el repo privado, crear `.env` a partir de `.env.example`.
4. `docker compose up -d --build`.
5. Caddy obtiene el certificado TLS automáticamente para `DUCKDNS_DOMAIN`.
6. Verificar servicios (`backend`, `bot`, `db`, `frontend`, `caddy`, `backup`).
7. Configurar el bot (BotFather), setear `TELEGRAM_BOT_TOKEN`, iniciar y `/start` para vincular.
8. Ajustar límites de memoria por servicio en Compose (`mem_limit`) para no superar 4 GB.

### 11.3 Consideraciones de memoria (4 GB)

- PostgreSQL con `shared_buffers` moderado; backend/bot con workers reducidos (uvicorn 1–2 workers).
- Frontend servido estático (nginx) para bajo consumo.
- Evitar servicios pesados extra (sin Redis salvo necesidad; estado temporal del bot en DB o memoria).

---

## 12. Casos borde y decisiones

1. **Día de recurrente > días del mes**: se dispara el **último día del mes** (`min(day_of_month, últimoDía)`).
2. **Doble aviso a los dos usuarios en recurrentes**: ambos reciben la tarjeta; el **primero que responde** resuelve la ocurrencia; al segundo se le informa que ya fue resuelta (evita doble registro).
3. **Sin respuesta a un recurrente**: se re-envía **al día siguiente** hasta aprobar/rechazar.
4. **Posponer**: suma **1 día** a `next_prompt_date` y reintenta.
5. **Cripto-estable**: saldo **manual en EUR**, sin cotizaciones en vivo.
6. **OpenAI caído / deshabilitado**: el bot usa **fallback por reglas + botones**; nunca queda inutilizable.
7. **Transferencias**: no cuentan como gasto/ingreso ni afectan presupuestos.
8. **Presupuesto**: el gastado suma **subcategorías** de la categoría grande; solo gastos.
9. **Alertas repetidas**: cada umbral (80/100) se envía **una vez por mes por presupuesto** (tabla `budget_alerts`).
10. **Soft delete**: archivar en lugar de borrar; los saldos y reportes se recalculan por exclusión.
11. **PIN desactivado**: si `SITE_ACCESS_PIN` está vacío, se omite la pantalla de PIN.
12. **Chat no vinculado**: al operar, el bot fuerza vinculación antes de continuar; resúmenes omiten usuarios sin chat sin error.
13. **Fechas y zona horaria**: almacenamiento en UTC, lógica de "mes"/"día" evaluada en **Europe/Lisbon**.
14. **Importes**: siempre positivos en DB; el signo lo da el `type`. Se rechazan importes ≤ 0.
15. **Eliminar pago de deuda / aporte de meta**: revierte el efecto (saldo/estado) por recálculo.
