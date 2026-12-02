"""Crear registro de adquisiciones de Observación Digital.

Revision ID: a61f0e2b93c7
Revises: 5e8c2a91b4d0
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a61f0e2b93c7"
down_revision: Union[str, Sequence[str], None] = "5e8c2a91b4d0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "adquisiciones_observacion_digital",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("observacion_digital_id", sa.Uuid(), nullable=False),
        sa.Column("origen", sa.String(length=60), nullable=False),
        sa.Column("fuente", sa.String(length=160), nullable=False),
        sa.Column("identidad_operacion", sa.String(length=1000), nullable=False),
        sa.Column("clave_idempotencia", sa.String(length=64), nullable=False),
        sa.Column("inventario_externo_id", sa.String(length=255), nullable=True),
        sa.Column("ejecucion_externa_id", sa.String(length=255), nullable=True),
        sa.Column("periodo_documental_desde", sa.Date(), nullable=True),
        sa.Column("periodo_documental_hasta", sa.Date(), nullable=True),
        sa.Column("fecha_adquisicion", sa.DateTime(timezone=True), nullable=True),
        sa.Column("registrada_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("estado_origen", sa.String(length=80), nullable=True),
        sa.Column(
            "estado_incorporacion",
            sa.String(length=30),
            server_default="NO_INCORPORADA",
            nullable=False,
        ),
        sa.Column("referencia_documental", sa.Text(), nullable=True),
        sa.Column("hashes_documentales", sa.JSON(), nullable=True),
        sa.Column("version_marco", sa.String(length=160), nullable=True),
        sa.Column("marco_snapshot", sa.JSON(), nullable=True),
        sa.CheckConstraint(
            "periodo_documental_desde IS NULL "
            "OR periodo_documental_hasta IS NULL "
            "OR periodo_documental_desde <= periodo_documental_hasta",
            name="ck_adquisicion_periodo_documental",
        ),
        sa.CheckConstraint(
            "estado_incorporacion IN "
            "('NO_INCORPORADA', 'PARCIAL', 'INCORPORADA')",
            name="ck_adquisicion_estado_incorporacion",
        ),
        sa.ForeignKeyConstraint(
            ["observacion_digital_id"],
            ["observaciones_digitales_proyecto.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "observacion_digital_id",
            "clave_idempotencia",
            name="uq_adquisicion_observacion_clave_idempotencia",
        ),
    )
    op.create_index(
        "ix_adquisiciones_observacion_digital_observacion_digital_id",
        "adquisiciones_observacion_digital",
        ["observacion_digital_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_adquisiciones_observacion_digital_observacion_digital_id",
        table_name="adquisiciones_observacion_digital",
    )
    op.drop_table("adquisiciones_observacion_digital")
