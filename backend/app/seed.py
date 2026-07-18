"""Seed idempotente: usuarios fijos (Lucho/Abril) y catálogo de categorías.

Se ejecuta al arrancar el backend. No duplica datos si ya existen.
"""
import logging

from sqlalchemy import select

from app.config import settings
from app.database import SessionLocal
from app.enums import CategoryType
from app.models import Category, User

logger = logging.getLogger("finanzas.seed")

# Catálogo inicial: (categoría grande, tipo, [subcategorías])
CATEGORY_CATALOG: list[tuple[str, CategoryType, list[str]]] = [
    ("Comida", CategoryType.gasto, ["Restaurante", "Súper", "Cafetería", "Delivery"]),
    ("Transporte", CategoryType.gasto, ["Combustible", "Transporte público", "Taxi/VTC", "Estacionamiento"]),
    ("Hogar", CategoryType.gasto, ["Alquiler", "Servicios (luz/agua/gas)", "Internet/Teléfono", "Mantenimiento"]),
    ("Salud", CategoryType.gasto, ["Farmacia", "Médico", "Seguro"]),
    ("Ocio", CategoryType.gasto, ["Suscripciones", "Salidas", "Viajes", "Hobbies"]),
    ("Compras", CategoryType.gasto, ["Ropa", "Tecnología", "Regalos"]),
    ("Personal", CategoryType.gasto, ["Cuidado personal", "Educación"]),
    ("Mascotas", CategoryType.gasto, ["Comida mascota", "Veterinario"]),
    ("Deudas", CategoryType.gasto, ["Pago de deuda"]),
    ("Otros gastos", CategoryType.gasto, ["Varios"]),
    ("Sueldo", CategoryType.ingreso, ["Salario", "Extra"]),
    ("Ingresos varios", CategoryType.ingreso, ["Reembolsos", "Regalos recibidos", "Ventas"]),
    ("Cobro de deuda", CategoryType.ingreso, ["Cobro de deuda"]),
]


def seed_users(db) -> None:
    fixed = [("lucho", settings.user_1_name), ("abril", settings.user_2_name)]
    for key, display_name in fixed:
        existing = db.scalar(select(User).where(User.key == key))
        if existing is None:
            db.add(User(key=key, display_name=display_name))
            logger.info("Usuario creado: %s (%s)", display_name, key)
        elif existing.display_name != display_name:
            existing.display_name = display_name
    db.commit()


def seed_categories(db) -> None:
    for parent_name, ctype, subs in CATEGORY_CATALOG:
        parent = db.scalar(
            select(Category).where(
                Category.name == parent_name,
                Category.parent_id.is_(None),
            )
        )
        if parent is None:
            parent = Category(name=parent_name, type=ctype, is_system=True)
            db.add(parent)
            db.flush()
            logger.info("Categoría creada: %s", parent_name)
        for sub_name in subs:
            sub = db.scalar(
                select(Category).where(
                    Category.name == sub_name,
                    Category.parent_id == parent.id,
                )
            )
            if sub is None:
                db.add(Category(name=sub_name, type=ctype, parent_id=parent.id, is_system=True))
    db.commit()


def run_seed() -> None:
    db = SessionLocal()
    try:
        seed_users(db)
        seed_categories(db)
        logger.info("Seed completado.")
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_seed()
