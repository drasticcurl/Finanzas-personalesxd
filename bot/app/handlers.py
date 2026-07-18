"""Handlers del bot de Telegram."""
import logging
from datetime import date

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, Update
from telegram.ext import (
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from app.api_client import api
from app.formatting import fmt_eur
from app.nlp import interpret

logger = logging.getLogger("bot.handlers")

# Estados de las conversaciones estructuradas
ASK_AMOUNT, ASK_ACCOUNT, ASK_CATEGORY = range(3)
TR_AMOUNT, TR_ORIGIN, TR_DEST = range(3, 6)


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
async def _require_user(update: Update) -> dict | None:
    """Devuelve el usuario vinculado al chat o None (y pide vincular)."""
    chat_id = update.effective_chat.id
    user = await api.resolve_chat(chat_id)
    return user


def _link_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[
            InlineKeyboardButton("Lucho", callback_data="link:lucho"),
            InlineKeyboardButton("Abril", callback_data="link:abril"),
        ]]
    )


async def _resolve_category_id(hint: str | None, tx_type: str) -> int | None:
    if not hint:
        return None
    cats = await api.get_categories()
    for c in cats:
        if c["name"].lower() == hint.lower() and c["type"] == tx_type:
            return c["id"]
    # buscar por nombre sin filtrar tipo
    for c in cats:
        if c["name"].lower() == hint.lower():
            return c["id"]
    return None


# ---------------------------------------------------------------------------
# /start y vinculación
# ---------------------------------------------------------------------------
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = await _require_user(update)
    if user is None:
        await update.message.reply_text(
            "¡Hola! 👋 Soy tu asistente de Finanzas del Hogar.\n"
            "Antes de empezar, decime quién sos:",
            reply_markup=_link_keyboard(),
        )
        return
    await update.message.reply_text(
        f"¡Hola {user['display_name']}! 👋\n\n"
        "Podés cargar movimientos escribiendo en lenguaje natural "
        "(ej. <i>gasté 20 en el súper</i>) o usar comandos:\n"
        "/gasto · /ingreso · /transferencia\n"
        "/saldos · /mes · /presupuesto\n"
        "/vincular · /ayuda",
        parse_mode="HTML",
    )


async def cmd_vincular(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "¿Quién sos? (esto revincula este chat)", reply_markup=_link_keyboard()
    )


async def cb_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_key = query.data.split(":", 1)[1]
    user = await api.link_chat(update.effective_chat.id, user_key)
    if user:
        await query.edit_message_text(
            f"✅ Listo, quedaste vinculado como <b>{user['display_name']}</b>.",
            parse_mode="HTML",
        )
    else:
        await query.edit_message_text("❌ No pude vincular el chat. Reintentá más tarde.")


async def cmd_ayuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "<b>Comandos disponibles</b>\n"
        "/gasto — cargar un gasto\n"
        "/ingreso — cargar un ingreso\n"
        "/transferencia — transferir entre cuentas\n"
        "/saldos — ver saldos de las cuentas\n"
        "/mes — gasto e ingreso del mes\n"
        "/presupuesto — presupuesto restante por categoría\n"
        "/vincular — revincular este chat\n\n"
        "También podés escribir libremente: <i>pagué 15,50 de nafta</i>.",
        parse_mode="HTML",
    )


# ---------------------------------------------------------------------------
# Consultas
# ---------------------------------------------------------------------------
async def cmd_saldos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await _require_user(update) is None:
        return await _ask_link(update)
    data = await api.get_balances()
    if not data:
        return await update.message.reply_text("No pude obtener los saldos.")
    lines = [f"• {a['name']}: {fmt_eur(a['balance'])}" for a in data["accounts"]]
    text = "🏦 <b>Saldos</b>\n" + "\n".join(lines) + f"\n\n<b>Total:</b> {fmt_eur(data['total'])}"
    await update.message.reply_text(text, parse_mode="HTML")


async def cmd_mes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await _require_user(update) is None:
        return await _ask_link(update)
    s = await api.get_month_summary()
    if not s:
        return await update.message.reply_text("No pude obtener el resumen del mes.")
    await update.message.reply_text(
        f"📊 <b>Mes {s['period_ym']}</b>\n"
        f"💸 Gastos: {fmt_eur(s['expense'])}\n"
        f"💰 Ingresos: {fmt_eur(s['income'])}\n"
        f"📈 Balance: {fmt_eur(s['income'] - s['expense'])}\n"
        f"🏦 Saldo total: {fmt_eur(s['total_balance'])}",
        parse_mode="HTML",
    )


async def cmd_presupuesto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await _require_user(update) is None:
        return await _ask_link(update)
    budgets = await api.get_budgets_summary()
    if not budgets:
        return await update.message.reply_text("No hay presupuestos definidos.")
    lines = []
    for b in budgets:
        emoji = "🔴" if b["percent"] >= 100 else "🟠" if b["percent"] >= 80 else "🟢"
        lines.append(
            f"{emoji} {b['category_name']}: {fmt_eur(b['spent'])} / {fmt_eur(b['limit'])} "
            f"({b['percent']:.0f}%) — queda {fmt_eur(b['remaining'])}"
        )
    await update.message.reply_text("📋 <b>Presupuestos</b>\n" + "\n".join(lines), parse_mode="HTML")


async def _ask_link(update: Update):
    await update.message.reply_text(
        "Primero vinculá este chat. ¿Quién sos?", reply_markup=_link_keyboard()
    )


# ---------------------------------------------------------------------------
# Lenguaje natural -> tarjeta de confirmación
# ---------------------------------------------------------------------------
async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = await _require_user(update)
    if user is None:
        return await _ask_link(update)

    text = update.message.text
    categories = await api.get_categories()
    result, engine = await interpret(text, categories)

    if result is None or not result.get("amount"):
        await update.message.reply_text(
            "No pude entender el importe 🤔. Probá algo como <i>gasté 20 en el súper</i> "
            "o usá /gasto para cargarlo paso a paso.",
            parse_mode="HTML",
        )
        return

    category_id = await _resolve_category_id(result.get("category_hint"), result["type"])
    pending = {
        "type": result["type"],
        "amount": result["amount"],
        "category_id": category_id,
        "category_hint": result.get("category_hint"),
        "note": result.get("note"),
    }
    context.user_data["pending_tx"] = pending

    accounts = await api.get_accounts()
    if not accounts:
        await update.message.reply_text("No hay cuentas creadas. Creá una en el panel web.")
        return

    tipo = "Gasto" if result["type"] == "gasto" else "Ingreso"
    cat_txt = result.get("category_hint") or "sin categoría"
    engine_txt = "🤖 IA" if engine == "openai" else "📝 reglas"
    card = (
        f"Detecté ({engine_txt}):\n"
        f"<b>{tipo}</b> de <b>{fmt_eur(result['amount'])}</b>\n"
        f"Categoría: {cat_txt}\n\n"
        f"Elegí la cuenta para guardarlo:"
    )
    buttons = [
        [InlineKeyboardButton(f"💾 {a['name']}", callback_data=f"tx:save:{a['id']}")]
        for a in accounts
    ]
    buttons.append([InlineKeyboardButton("❌ Cancelar", callback_data="tx:cancel")])
    await update.message.reply_text(
        card, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(buttons)
    )


async def cb_tx(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    parts = query.data.split(":")
    action = parts[1]

    if action == "cancel":
        context.user_data.pop("pending_tx", None)
        return await query.edit_message_text("Cancelado.")

    pending = context.user_data.get("pending_tx")
    if not pending:
        return await query.edit_message_text("La operación expiró. Cargala de nuevo.")

    account_id = int(parts[2])
    user = await api.resolve_chat(update.effective_chat.id)
    if user is None:
        return await query.edit_message_text("Vinculá el chat primero con /vincular.")

    payload = {
        "user_key": user["key"],
        "type": pending["type"],
        "amount": pending["amount"],
        "account_id": account_id,
        "category_id": pending.get("category_id"),
        "note": pending.get("note"),
    }
    ok, res = await api.quick_tx(payload)
    context.user_data.pop("pending_tx", None)
    if ok:
        tipo = "Gasto" if pending["type"] == "gasto" else "Ingreso"
        await query.edit_message_text(
            f"✅ {tipo} de {fmt_eur(pending['amount'])} registrado.", parse_mode="HTML"
        )
    else:
        await query.edit_message_text(f"❌ Error: {res}")


# ---------------------------------------------------------------------------
# Recurrentes: callbacks de la tarjeta enviada por el backend
# ---------------------------------------------------------------------------
async def cb_recurring(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    _, action, item_id = query.data.split(":")
    user = await api.resolve_chat(update.effective_chat.id)
    user_key = user["key"] if user else None

    res = await api.resolve_recurring(action, int(item_id), user_key)
    if res is None:
        return await query.edit_message_text("❌ No pude procesar la respuesta.")

    status = res.get("status")
    if status == "aprobado":
        await query.edit_message_text("✅ Registrado.")
    elif status == "rechazado":
        await query.edit_message_text("❌ No registrado.")
    elif status == "pospuesto":
        await query.edit_message_text("🕑 Pospuesto. Te pregunto de nuevo mañana.")
    elif status == "ya_resuelto":
        await query.edit_message_text("Este vencimiento ya fue resuelto por el otro usuario. 👍")
    else:
        await query.edit_message_text("Listo.")


# ---------------------------------------------------------------------------
# Flujo estructurado: /gasto y /ingreso (ConversationHandler)
# ---------------------------------------------------------------------------
async def cmd_gasto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    return await _start_structured(update, context, "gasto")


async def cmd_ingreso(update: Update, context: ContextTypes.DEFAULT_TYPE):
    return await _start_structured(update, context, "ingreso")


async def _start_structured(update: Update, context, tx_type: str):
    if await _require_user(update) is None:
        await _ask_link(update)
        return ConversationHandler.END
    context.user_data["struct"] = {"type": tx_type}
    tipo = "gasto" if tx_type == "gasto" else "ingreso"
    await update.message.reply_text(f"Nuevo {tipo}. ¿Cuál es el importe? (ej. 25,50)")
    return ASK_AMOUNT


async def struct_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    from app.nlp import _parse_amount

    amount = _parse_amount(update.message.text)
    if amount is None:
        await update.message.reply_text("No entendí el importe. Probá con un número, ej. 25,50.")
        return ASK_AMOUNT
    context.user_data["struct"]["amount"] = amount
    accounts = await api.get_accounts()
    if not accounts:
        await update.message.reply_text("No hay cuentas. Creá una en el panel.")
        return ConversationHandler.END
    buttons = [[InlineKeyboardButton(a["name"], callback_data=f"sacc:{a['id']}")] for a in accounts]
    await update.message.reply_text("¿En qué cuenta?", reply_markup=InlineKeyboardMarkup(buttons))
    return ASK_ACCOUNT


async def struct_account(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data["struct"]["account_id"] = int(query.data.split(":")[1])
    tx_type = context.user_data["struct"]["type"]
    cats = await api.get_categories()
    # categorías grandes del tipo correspondiente
    bigs = [c for c in cats if c["parent_id"] is None and c["type"] == tx_type]
    buttons = [[InlineKeyboardButton(c["name"], callback_data=f"scat:{c['id']}")] for c in bigs[:12]]
    buttons.append([InlineKeyboardButton("Sin categoría", callback_data="scat:0")])
    await query.edit_message_text("¿Categoría?", reply_markup=InlineKeyboardMarkup(buttons))
    return ASK_CATEGORY


async def struct_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    cat_id = int(query.data.split(":")[1])
    struct = context.user_data.get("struct", {})
    user = await api.resolve_chat(update.effective_chat.id)
    payload = {
        "user_key": user["key"],
        "type": struct["type"],
        "amount": struct["amount"],
        "account_id": struct["account_id"],
        "category_id": cat_id or None,
    }
    ok, res = await api.quick_tx(payload)
    context.user_data.pop("struct", None)
    if ok:
        tipo = "Gasto" if struct["type"] == "gasto" else "Ingreso"
        await query.edit_message_text(f"✅ {tipo} de {fmt_eur(struct['amount'])} registrado.")
    else:
        await query.edit_message_text(f"❌ Error: {res}")
    return ConversationHandler.END


async def cancel_conv(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("struct", None)
    if update.message:
        await update.message.reply_text("Cancelado.")
    return ConversationHandler.END


# ---------------------------------------------------------------------------
# /transferencia (ConversationHandler)
# ---------------------------------------------------------------------------
async def cmd_transferencia(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await _require_user(update) is None:
        await _ask_link(update)
        return ConversationHandler.END
    context.user_data["tr"] = {}
    await update.message.reply_text("Transferencia. ¿Importe? (ej. 100)")
    return TR_AMOUNT


async def tr_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    from app.nlp import _parse_amount

    amount = _parse_amount(update.message.text)
    if amount is None:
        await update.message.reply_text("Importe inválido. Probá de nuevo.")
        return TR_AMOUNT
    context.user_data["tr"]["amount"] = amount
    accounts = await api.get_accounts()
    context.user_data["tr"]["accounts"] = accounts
    buttons = [[InlineKeyboardButton(a["name"], callback_data=f"trorig:{a['id']}")] for a in accounts]
    await update.message.reply_text("¿Cuenta origen?", reply_markup=InlineKeyboardMarkup(buttons))
    return TR_ORIGIN


async def tr_origin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    origin = int(query.data.split(":")[1])
    context.user_data["tr"]["origin"] = origin
    accounts = context.user_data["tr"]["accounts"]
    buttons = [
        [InlineKeyboardButton(a["name"], callback_data=f"trdest:{a['id']}")]
        for a in accounts
        if a["id"] != origin
    ]
    await query.edit_message_text("¿Cuenta destino?", reply_markup=InlineKeyboardMarkup(buttons))
    return TR_DEST


async def tr_dest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    dest = int(query.data.split(":")[1])
    tr = context.user_data.get("tr", {})
    # La transferencia se registra vía backend interno usando quick-tx no aplica;
    # se usa el endpoint de transferencia autenticado. Para el bot usamos quick-tx
    # de gasto/ingreso no sirve, así que llamamos al endpoint interno dedicado.
    from app.api_client import api as _api

    resp = await _api._request(
        "POST",
        "/api/bot/transfer",
        json={
            "amount": tr["amount"],
            "account_id": tr["origin"],
            "dest_account_id": dest,
        },
    )
    context.user_data.pop("tr", None)
    if resp is not None and resp.status_code == 201:
        await query.edit_message_text(f"✅ Transferencia de {fmt_eur(tr['amount'])} registrada.")
    else:
        detail = "error"
        try:
            detail = resp.json().get("detail", "error") if resp else "sin conexión"
        except Exception:  # noqa: BLE001
            pass
        await query.edit_message_text(f"❌ No se pudo transferir: {detail}")
    return ConversationHandler.END


# ---------------------------------------------------------------------------
# Registro de handlers
# ---------------------------------------------------------------------------
def register_handlers(app):
    # Conversaciones estructuradas
    gasto_conv = ConversationHandler(
        entry_points=[CommandHandler("gasto", cmd_gasto), CommandHandler("ingreso", cmd_ingreso)],
        states={
            ASK_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, struct_amount)],
            ASK_ACCOUNT: [CallbackQueryHandler(struct_account, pattern=r"^sacc:")],
            ASK_CATEGORY: [CallbackQueryHandler(struct_category, pattern=r"^scat:")],
        },
        fallbacks=[CommandHandler("cancelar", cancel_conv)],
    )
    transfer_conv = ConversationHandler(
        entry_points=[CommandHandler("transferencia", cmd_transferencia)],
        states={
            TR_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, tr_amount)],
            TR_ORIGIN: [CallbackQueryHandler(tr_origin, pattern=r"^trorig:")],
            TR_DEST: [CallbackQueryHandler(tr_dest, pattern=r"^trdest:")],
        },
        fallbacks=[CommandHandler("cancelar", cancel_conv)],
    )

    app.add_handler(gasto_conv)
    app.add_handler(transfer_conv)

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("vincular", cmd_vincular))
    app.add_handler(CommandHandler("ayuda", cmd_ayuda))
    app.add_handler(CommandHandler("saldos", cmd_saldos))
    app.add_handler(CommandHandler("mes", cmd_mes))
    app.add_handler(CommandHandler("presupuesto", cmd_presupuesto))

    app.add_handler(CallbackQueryHandler(cb_link, pattern=r"^link:"))
    app.add_handler(CallbackQueryHandler(cb_tx, pattern=r"^tx:"))
    app.add_handler(CallbackQueryHandler(cb_recurring, pattern=r"^rec:"))

    # Texto libre (lenguaje natural)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
