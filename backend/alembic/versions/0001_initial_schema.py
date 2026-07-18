"""Esquema inicial: crea todas las tablas desde el metadata de los modelos.

Revision ID: 0001_initial
Revises:
Create Date: 2026-01-01

Para un proyecto nuevo usamos create_all/drop_all a partir del metadata,
lo que garantiza que el esquema coincida exactamente con los modelos.
Las migraciones siguientes deberían usar autogenerate.
"""
from typing import Sequence, Union

from alembic import op

from app.database import Base
import app.models  # noqa: F401

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
