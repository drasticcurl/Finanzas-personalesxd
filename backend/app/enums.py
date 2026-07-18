"""Enumeraciones del dominio."""
import enum


class AccountType(str, enum.Enum):
    efectivo = "efectivo"
    banco = "banco"
    tarjeta_credito = "tarjeta_credito"
    billetera = "billetera"
    cripto_estable = "cripto_estable"
    otros = "otros"


class OwnerLabel(str, enum.Enum):
    lucho = "lucho"
    abril = "abril"
    compartida = "compartida"


class TxType(str, enum.Enum):
    gasto = "gasto"
    ingreso = "ingreso"
    transferencia = "transferencia"


class CategoryType(str, enum.Enum):
    gasto = "gasto"
    ingreso = "ingreso"


class RecurringType(str, enum.Enum):
    gasto = "gasto"
    ingreso = "ingreso"


class RecurringStatusPeriod(str, enum.Enum):
    pendiente = "pendiente"
    aprobado = "aprobado"
    rechazado = "rechazado"
    pospuesto = "pospuesto"


class DebtType(str, enum.Enum):
    me_deben = "me_deben"
    yo_debo = "yo_debo"


class DebtStatus(str, enum.Enum):
    pendiente = "pendiente"
    parcial = "parcial"
    saldada = "saldada"


class GoalStatus(str, enum.Enum):
    activa = "activa"
    completada = "completada"


class BudgetPeriod(str, enum.Enum):
    mensual = "mensual"


class AlertKind(str, enum.Enum):
    umbral_80 = "umbral_80"
    umbral_100 = "umbral_100"
