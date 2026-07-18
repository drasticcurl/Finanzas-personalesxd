# Requisitos — Finanzas del Hogar

## Introducción

**Finanzas del Hogar** es una aplicación de finanzas personales pensada para una **pareja** (dos usuarios: **Lucho** y **Abril**), inspirada en *Wallet by BudgetBakers*. Consta de dos interfaces que comparten el mismo backend y la misma base de datos:

- Un **panel web** (responsive, mobile-first, estética "Apple liquid glass").
- Un **bot de Telegram** para carga rápida, consultas y alertas.

La carga de datos es **100% manual** (sin sincronización bancaria ni escaneo de tickets). La moneda es **única: EUR**, con formato `1.234,56 €`. El idioma de toda la aplicación es **español**. La zona horaria de referencia es **Europe/Lisbon**.

No existe privacidad entre los dos usuarios: **ambos ven absolutamente todo**. Las cuentas tienen un "dueño" que es solo una **etiqueta organizativa**, no una restricción de visibilidad.

El sistema corre en una **VPS Hetzner (4 GB RAM)** con **Docker / Docker Compose**, detrás de un reverse proxy con HTTPS automático, con dominio provisto por **DuckDNS** y **backups diarios** de la base de datos.

### Glosario

- **Usuario**: una de las dos personas fijas (Lucho o Abril).
- **Cuenta**: contenedor de saldo (efectivo, banco, tarjeta, billetera, cripto-estable, otros).
- **Movimiento / transacción**: gasto, ingreso o transferencia.
- **Categoría / subcategoría**: clasificación jerárquica de los movimientos.
- **Presupuesto**: límite mensual de gasto por categoría grande.
- **Recurrente**: gasto/ingreso fijo que se recuerda cada mes y requiere aprobación manual.
- **Deuda**: dinero que un tercero le debe a la pareja, o que la pareja le debe a un tercero.
- **Meta**: objetivo de ahorro con importe objetivo y progreso por aportes manuales.

---

## Requisito 1 — Usuarios y acceso al panel

**Historia de usuario:** Como miembro de la pareja, quiero acceder al panel eligiendo mi nombre y protegido por un PIN de sitio, para que solo nosotros podamos entrar sin fricción de contraseñas individuales.

### Criterios de aceptación

1. CUANDO el sistema se inicializa, EL SISTEMA DEBERÁ existir exactamente con dos usuarios fijos llamados **Lucho** y **Abril**, sin ninguna funcionalidad de registro abierto.
2. CUANDO un usuario abre el panel por primera vez en un dispositivo Y el PIN de sitio está configurado, EL SISTEMA DEBERÁ solicitar un **PIN de 4 dígitos** antes de permitir cualquier otra acción.
3. CUANDO el PIN de 4 dígitos ingresado es correcto, EL SISTEMA DEBERÁ recordar ese dispositivo como autorizado y NO volver a pedir el PIN en visitas posteriores.
4. CUANDO el PIN de sitio ingresado es incorrecto, EL SISTEMA DEBERÁ rechazar el acceso y permitir reintentar.
5. SI la variable de entorno del PIN de sitio está vacía o desactivada, ENTONCES EL SISTEMA DEBERÁ omitir la pantalla de PIN por completo.
6. CUANDO el dispositivo ya está autorizado, EL SISTEMA DEBERÁ mostrar una pantalla de selección de usuario donde se elige **Lucho** o **Abril** sin contraseña individual.
7. CUANDO un usuario selecciona su nombre, EL SISTEMA DEBERÁ crear una sesión persistente (token de larga duración) para no requerir re-selección en cada visita.
8. EL SISTEMA DEBERÁ permitir cambiar de usuario activo en cualquier momento desde el panel sin cerrar la aplicación.
9. EL SISTEMA DEBERÁ garantizar que ambos usuarios vean todos los datos (cuentas, movimientos, presupuestos, deudas, metas) sin restricción de privacidad entre ellos.

---

## Requisito 2 — Gestión de cuentas

**Historia de usuario:** Como usuario, quiero crear y administrar varias cuentas de distintos tipos, para reflejar dónde tengo mi dinero (efectivo, banco, tarjeta, cripto-estable, etc.).

### Criterios de aceptación

1. EL SISTEMA DEBERÁ permitir crear cuentas de los tipos: **efectivo, banco, tarjeta de crédito, billetera, cripto-estable y otros**.
2. CUANDO se crea una cuenta, EL SISTEMA DEBERÁ permitir asignar un **nombre**, un **tipo**, un **dueño** (Lucho, Abril o compartida) y un **saldo inicial** en EUR.
3. EL SISTEMA DEBERÁ tratar el campo "dueño" como una **etiqueta organizativa** que no restringe la visibilidad ni la operación por parte del otro usuario.
4. EL SISTEMA DEBERÁ permitir que cada usuario tenga múltiples cuentas y que existan cuentas **compartidas** (ejemplo: un usuario con 2 cuentas propias + 1 compartida, y el otro con 1 propia + la misma compartida).
5. CUANDO una cuenta es de tipo **cripto-estable** (USDT/EURC), EL SISTEMA DEBERÁ tratar su saldo como un **valor manual en EUR**, SIN consultar cotizaciones en vivo.
6. CUANDO se consulta el saldo de una cuenta, EL SISTEMA DEBERÁ calcularlo como el saldo inicial más/menos todos los movimientos que la afectan.
7. EL SISTEMA DEBERÁ permitir editar y archivar (soft delete) una cuenta, conservando su histórico de movimientos.
8. CUANDO una cuenta está archivada, EL SISTEMA DEBERÁ excluirla de las listas de selección para nuevos movimientos, pero mantenerla visible en reportes históricos.
9. EL SISTEMA DEBERÁ mostrar todos los importes con formato de euro `1.234,56 €`.

---

## Requisito 3 — Movimientos (gastos e ingresos)

**Historia de usuario:** Como usuario, quiero registrar gastos e ingresos manualmente desde la web y desde el bot, para llevar el control de mi dinero.

### Criterios de aceptación

1. EL SISTEMA DEBERÁ permitir registrar movimientos de tipo **gasto**, **ingreso** y **transferencia**.
2. CUANDO se registra un gasto o ingreso, EL SISTEMA DEBERÁ requerir: **importe**, **cuenta**, **categoría** (y subcategoría opcional), **fecha** y opcionalmente una **nota**.
3. CUANDO se registra un movimiento, EL SISTEMA DEBERÁ guardar qué **usuario** lo creó y la **fecha/hora** de creación.
4. CUANDO se registra un **gasto**, EL SISTEMA DEBERÁ **restar** el importe del saldo de la cuenta asociada.
5. CUANDO se registra un **ingreso**, EL SISTEMA DEBERÁ **sumar** el importe al saldo de la cuenta asociada.
6. EL SISTEMA DEBERÁ permitir editar y eliminar (soft delete) movimientos, recalculando los saldos afectados.
7. EL SISTEMA DEBERÁ permitir filtrar y listar movimientos por fecha, cuenta, categoría y tipo.
8. CUANDO se registra un movimiento con fecha, EL SISTEMA DEBERÁ aceptar fechas pasadas (para carga diferida) y rechazar importes menores o iguales a cero.

---

## Requisito 4 — Transferencias entre cuentas

**Historia de usuario:** Como usuario, quiero transferir dinero entre dos cuentas (por ejemplo cuando uno le pasa plata al otro), para mantener los saldos correctos sin contar el movimiento como gasto o ingreso.

### Criterios de aceptación

1. CUANDO se crea una transferencia, EL SISTEMA DEBERÁ requerir una **cuenta origen**, una **cuenta destino**, un **importe** y una **fecha**.
2. CUANDO se confirma una transferencia, EL SISTEMA DEBERÁ **restar** el importe de la cuenta origen y **sumarlo** a la cuenta destino.
3. EL SISTEMA DEBERÁ garantizar que la cuenta origen y la cuenta destino sean **distintas**.
4. EL SISTEMA DEBERÁ excluir las transferencias de los cálculos de gasto e ingreso (no afectan presupuestos ni totales de gasto/ingreso).
5. CUANDO se elimina una transferencia, EL SISTEMA DEBERÁ revertir el efecto en ambas cuentas.
6. EL SISTEMA DEBERÁ representar la transferencia de forma consistente (par de movimientos vinculados o registro único con doble cuenta) para poder revertirla de forma atómica.

---

## Requisito 5 — Categorías y subcategorías

**Historia de usuario:** Como usuario, quiero clasificar mis movimientos en categorías grandes y subcategorías predefinidas en español y editables, para analizar en qué gasto.

### Criterios de aceptación

1. CUANDO el sistema se inicializa, EL SISTEMA DEBERÁ crear un **catálogo predefinido** de categorías grandes con subcategorías, en español (ejemplo: **Comida** → *Restaurante*, *Súper*; **Transporte** → *Combustible*, *Transporte público*).
2. EL SISTEMA DEBERÁ permitir **crear, editar y archivar** (soft delete) categorías y subcategorías.
3. EL SISTEMA DEBERÁ asociar cada categoría a un **tipo** (gasto o ingreso) para filtrar correctamente en los formularios.
4. CUANDO se archiva una categoría con movimientos asociados, EL SISTEMA DEBERÁ conservar el histórico y evitar su selección en nuevos movimientos.
5. EL SISTEMA DEBERÁ permitir asignar un **ícono y/o color** a cada categoría para su representación visual.

---

## Requisito 6 — Presupuestos y alertas

**Historia de usuario:** Como usuario, quiero definir presupuestos mensuales por categoría y recibir alertas por Telegram al acercarme (80%) y superar (100%) el límite, para no gastar de más.

### Criterios de aceptación

1. EL SISTEMA DEBERÁ permitir definir presupuestos **mensuales** asociados a una **categoría grande** de tipo gasto, con un **importe límite** en EUR.
2. CUANDO se calcula el gasto de un presupuesto, EL SISTEMA DEBERÁ sumar el gasto de la categoría grande **incluyendo todas sus subcategorías** dentro del mes en curso.
3. EL SISTEMA DEBERÁ permitir asignar cada presupuesto a **uno o ambos usuarios** (destinatarios de las alertas).
4. CUANDO el gasto acumulado de un presupuesto alcanza o supera el **80%** del límite, EL SISTEMA DEBERÁ enviar una alerta por Telegram **solo a los usuarios asignados** a ese presupuesto.
5. CUANDO el gasto acumulado de un presupuesto alcanza o supera el **100%** del límite, EL SISTEMA DEBERÁ enviar una alerta de superación por Telegram **solo a los usuarios asignados**.
6. EL SISTEMA DEBERÁ enviar **cada tipo de alerta (80% y 100%) una sola vez por presupuesto y por mes** para evitar spam.
7. CUANDO comienza un nuevo mes, EL SISTEMA DEBERÁ reiniciar el cálculo del gasto del presupuesto y el estado de las alertas.
8. EL SISTEMA DEBERÁ mostrar en el panel el progreso de cada presupuesto (gastado, restante y porcentaje).
9. EL SISTEMA DEBERÁ aplicar los presupuestos **solo a movimientos de tipo gasto** (excluyendo ingresos y transferencias).

---

## Requisito 7 — Gastos recurrentes con aprobación

**Historia de usuario:** Como usuario, quiero definir gastos/ingresos fijos que el bot me recuerde el día del vencimiento y pida aprobación antes de registrarlos, para no descontar automáticamente algo que quizá no ocurrió.

### Criterios de aceptación

1. CUANDO se define un recurrente, EL SISTEMA DEBERÁ requerir: **importe**, **cuenta**, **categoría**, **tipo** (gasto/ingreso) y **día del mes** de vencimiento.
2. EL SISTEMA DEBERÁ **NO** registrar automáticamente ninguna transacción de un recurrente.
3. CUANDO llega el día del vencimiento, EL SISTEMA DEBERÁ enviar por Telegram **a ambos usuarios** una tarjeta de confirmación con botones **Sí / No / Posponer**.
4. CUANDO un usuario responde **Sí**, EL SISTEMA DEBERÁ registrar la transacción correspondiente afectando el saldo de la cuenta, y marcar el recurrente como resuelto para ese período.
5. CUANDO un usuario responde **No**, EL SISTEMA DEBERÁ NO registrar la transacción y marcar el recurrente como rechazado para ese período.
6. CUANDO un usuario responde **Posponer**, EL SISTEMA DEBERÁ reprogramar el recordatorio para el **día siguiente** y volver a preguntar.
7. SI nadie responde durante el día, ENTONCES EL SISTEMA DEBERÁ **volver a enviar el recordatorio al día siguiente** hasta que se apruebe o rechace.
8. CUANDO el día del mes configurado es mayor que la cantidad de días del mes en curso (ej. día 31 en febrero), EL SISTEMA DEBERÁ disparar el recordatorio el **último día del mes**.
9. CUANDO un recurrente ya fue resuelto (aprobado o rechazado) en el período actual, EL SISTEMA DEBERÁ NO volver a recordarlo hasta el próximo período.

---

## Requisito 8 — Deudas con terceros

**Historia de usuario:** Como usuario, quiero registrar deudas con terceros ("me deben" / "yo debo"), con pagos parciales y vencimiento opcional, para no perder de vista lo que se debe.

### Criterios de aceptación

1. EL SISTEMA DEBERÁ permitir crear deudas de tipo **"me deben"** (por cobrar) y **"yo debo"** (por pagar), siempre con **un tercero** (no entre Lucho y Abril).
2. CUANDO se crea una deuda, EL SISTEMA DEBERÁ requerir: **nombre del tercero**, **importe total**, **tipo** y opcionalmente una **fecha de vencimiento** y una **nota**.
3. EL SISTEMA DEBERÁ permitir registrar **pagos parciales** sobre una deuda, mostrando el importe pagado y el saldo pendiente.
4. CUANDO se registra un pago (parcial o total) de una deuda, EL SISTEMA DEBERÁ **impactar el saldo de la cuenta** elegida para pagar/cobrar (generando el movimiento correspondiente).
5. CUANDO la suma de pagos alcanza el importe total, EL SISTEMA DEBERÁ marcar la deuda como **saldada**.
6. EL SISTEMA DEBERÁ mostrar el estado de cada deuda (pendiente, parcialmente pagada, saldada) y el total por cobrar y por pagar.
7. EL SISTEMA DEBERÁ permitir editar y eliminar (soft delete) deudas y sus pagos, revirtiendo los efectos en los saldos.

---

## Requisito 9 — Metas de ahorro

**Historia de usuario:** Como usuario, quiero definir metas de ahorro con un importe objetivo e ir sumando aportes manuales, para seguir mi progreso.

### Criterios de aceptación

1. CUANDO se crea una meta, EL SISTEMA DEBERÁ requerir: **nombre**, **importe objetivo** y opcionalmente una **fecha límite**.
2. EL SISTEMA DEBERÁ permitir registrar **aportes manuales** a una meta, cada uno con importe y fecha.
3. CUANDO se consulta una meta, EL SISTEMA DEBERÁ calcular el **progreso** como la suma de los aportes sobre el importe objetivo (importe acumulado, restante y porcentaje).
4. CUANDO la suma de aportes alcanza o supera el objetivo, EL SISTEMA DEBERÁ marcar la meta como **completada**.
5. EL SISTEMA DEBERÁ permitir editar y eliminar (soft delete) metas y aportes.

---

## Requisito 10 — Dashboard y reportes

**Historia de usuario:** Como usuario, quiero un dashboard con buenos gráficos y pestañas para cada área, para entender de un vistazo el estado de nuestras finanzas.

### Criterios de aceptación

1. EL SISTEMA DEBERÁ mostrar un **dashboard** con: **saldo total** (suma de todas las cuentas), **gasto e ingreso del mes**, **gasto por categoría**, **evolución mensual** y **últimos movimientos**.
2. EL SISTEMA DEBERÁ ofrecer pestañas para: **movimientos**, **presupuestos**, **cuentas**, **deudas** y **metas**.
3. EL SISTEMA DEBERÁ presentar los gráficos de forma clara y legible tanto en **móvil** como en **desktop**.
4. EL SISTEMA DEBERÁ mostrar todos los valores en **EUR** con formato `1.234,56 €` y textos en **español**.
5. CUANDO cambian los datos (nuevo movimiento, edición, borrado), EL SISTEMA DEBERÁ reflejar los cambios en el dashboard sin requerir recarga manual completa.
6. EL SISTEMA DEBERÁ permitir filtrar reportes por rango de fechas y por cuenta/categoría.

---

## Requisito 11 — Bot de Telegram: carga y consultas

**Historia de usuario:** Como usuario, quiero usar un bot de Telegram que entienda lenguaje natural y comandos/botones estructurados, para cargar movimientos y consultar mis finanzas rápido.

### Criterios de aceptación

1. EL SISTEMA DEBERÁ ofrecer un bot de **Telegram** (no WhatsApp) conectado al mismo backend y base de datos que el panel.
2. CUANDO un usuario escribe un mensaje en **lenguaje natural** (ej. "gasté 20 en el súper"), EL SISTEMA DEBERÁ interpretarlo usando la **API de OpenAI** para extraer importe, tipo, categoría y cuenta.
3. CUANDO OpenAI interpreta un mensaje, EL SISTEMA DEBERÁ mostrar una **tarjeta de confirmación** con los datos detectados antes de registrar el movimiento.
4. SI la API de OpenAI falla o no está disponible, ENTONCES EL SISTEMA DEBERÁ usar un **fallback** (parser por reglas y/o flujo por botones/comandos) para seguir permitiendo la carga.
5. EL SISTEMA DEBERÁ ofrecer **comandos y botones estructurados** para: cargar gasto, cargar ingreso, transferencia, ver saldos, ver gasto del mes y ver presupuesto restante.
6. CUANDO un usuario solicita una consulta (saldos, gasto del mes, presupuesto restante), EL SISTEMA DEBERÁ responder con la información actualizada.
7. EL SISTEMA DEBERÁ atribuir cada movimiento cargado por el bot al **usuario vinculado** a ese chat de Telegram.

---

## Requisito 12 — Bot de Telegram: vinculación y resúmenes

**Historia de usuario:** Como usuario, quiero vincular mi chat de Telegram a mi identidad la primera vez y recibir resúmenes automáticos, para tener mis finanzas siempre a mano.

### Criterios de aceptación

1. CUANDO un chat de Telegram interactúa por primera vez con el bot, EL SISTEMA DEBERÁ preguntar **quién es** (Lucho o Abril) y **guardar** la asociación chat ↔ usuario.
2. CUANDO un chat ya está vinculado, EL SISTEMA DEBERÁ reconocer automáticamente al usuario en las siguientes interacciones.
3. EL SISTEMA DEBERÁ permitir **re-vincular** o cambiar la asociación de un chat si es necesario.
4. EL SISTEMA DEBERÁ enviar un **resumen semanal** automático **los lunes a las 09:00 (Europe/Lisbon)** con lo relevante de la semana.
5. EL SISTEMA DEBERÁ enviar un **resumen mensual** automático **el día 1 a las 09:00 (Europe/Lisbon)** con lo relevante del mes anterior.
6. EL SISTEMA DEBERÁ enviar los resúmenes a **ambos usuarios** vinculados.
7. SI un usuario no está vinculado, ENTONCES EL SISTEMA DEBERÁ omitir el envío a ese usuario sin generar error.

---

## Requisito 13 — Despliegue, infraestructura y backups

**Historia de usuario:** Como dueño del sistema, quiero desplegar todo con Docker en una VPS Hetzner con HTTPS y backups diarios, para que sea estable, seguro y recuperable.

### Criterios de aceptación

1. EL SISTEMA DEBERÁ ejecutarse íntegramente con **Docker / Docker Compose** en una VPS Hetzner de 4 GB RAM.
2. EL SISTEMA DEBERÁ exponerse por **HTTPS** mediante un reverse proxy con certificados automáticos, usando un dominio de **DuckDNS**.
3. EL SISTEMA DEBERÁ persistir los datos en **PostgreSQL** con volumen persistente.
4. EL SISTEMA DEBERÁ ejecutar **backups automáticos diarios** de la base de datos, almacenados en la propia VPS.
5. EL SISTEMA DEBERÁ aplicar una **retención de backups configurable**, con valor por defecto de **7 días**, eliminando los backups más antiguos.
6. EL SISTEMA DEBERÁ permitir configurar todos los secretos y parámetros por **variables de entorno** (`.env`), sin credenciales en el código.
7. EL SISTEMA DEBERÁ mantenerse dentro de los límites de memoria de la VPS (4 GB), evitando servicios innecesariamente pesados.

---

## Requisito 14 — Seguridad

**Historia de usuario:** Como dueño del sistema, quiero proteger el panel y la comunicación interna, para evitar accesos no deseados desde internet.

### Criterios de aceptación

1. EL SISTEMA DEBERÁ proteger el panel web con el **PIN de sitio de 4 dígitos** cuando esté configurado, y permitir desactivarlo por variable de entorno.
2. EL SISTEMA DEBERÁ proteger la comunicación **backend ↔ bot** con una **clave interna** compartida (no expuesta al cliente).
3. EL SISTEMA DEBERÁ almacenar todos los secretos (token de Telegram, clave de OpenAI, PIN de sitio, clave interna, credenciales de base de datos) exclusivamente en variables de entorno.
4. EL SISTEMA DEBERÁ servir todo el tráfico externo por **HTTPS**.
5. EL SISTEMA DEBERÁ validar que solo chats de Telegram **vinculados** a Lucho o Abril puedan operar sobre los datos.
6. EL SISTEMA DEBERÁ registrar (log) los intentos de acceso fallidos al PIN de sitio para diagnóstico básico.
