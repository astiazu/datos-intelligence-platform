"""Crear bitacora de intentos de reinspeccion documental.

Revision ID: 5e8c2a91b4d0
Revises: 2c165778edf1
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "5e8c2a91b4d0"
down_revision = "2c165778edf1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "intentos_reinspeccion_documental",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("ejecucion_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("publicacion_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("numero_intento", sa.Integer(), nullable=False),
        sa.Column("estado", sa.String(length=20), nullable=False),
        sa.Column("estado_recuperacion", sa.String(length=20), nullable=False),
        sa.Column("estado_comparacion", sa.String(length=30), nullable=False),
        sa.Column("estado_incorporacion", sa.String(length=25), nullable=False),
        sa.Column("evidencia_anterior_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("evidencia_nueva_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("url_solicitada", sa.Text(), nullable=False),
        sa.Column("url_recuperada", sa.Text(), nullable=True),
        sa.Column("hash_anterior", sa.String(length=64), nullable=True),
        sa.Column("hash_actual", sa.String(length=64), nullable=True),
        sa.Column("motivo", sa.Text(), nullable=True),
        sa.Column("iniciado_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finalizado_en", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ejecucion_id", "publicacion_id", "numero_intento", name="uq_reinspeccion_corte_publicacion_intento"),
        sa.CheckConstraint("numero_intento >= 1", name="ck_reinspeccion_numero_intento_positivo"),
        sa.CheckConstraint("estado IN ('INICIADO', 'COMPLETADO', 'FALLIDO')", name="ck_reinspeccion_estado"),
        sa.CheckConstraint("estado_recuperacion IN ('NO_INTENTADA', 'RECUPERADA', 'NO_RECUPERABLE')", name="ck_reinspeccion_recuperacion"),
        sa.CheckConstraint("estado_comparacion IN ('NO_APLICA', 'SIN_CAMBIOS', 'MODIFICADO', 'SIN_BASE_COMPARABLE')", name="ck_reinspeccion_comparacion"),
        sa.CheckConstraint("estado_incorporacion IN ('NO_EVALUADA', 'INCORPORADA', 'NO_INCORPORADA')", name="ck_reinspeccion_incorporacion"),
        sa.CheckConstraint("estado_recuperacion = 'RECUPERADA' OR estado_comparacion = 'NO_APLICA'", name="ck_reinspeccion_comparacion_requiere_recuperacion"),
        sa.CheckConstraint("estado_incorporacion != 'INCORPORADA' OR evidencia_nueva_id IS NOT NULL", name="ck_reinspeccion_incorporacion_requiere_evidencia"),
        sa.ForeignKeyConstraint(["ejecucion_id"], ["ejecuciones_observacion_digital.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["publicacion_id"], ["publicaciones_digitales_observadas.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["evidencia_anterior_id"], ["evidencias_digitales.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["evidencia_nueva_id"], ["evidencias_digitales.id"], ondelete="RESTRICT"),
    )
    op.create_index("ix_intentos_reinspeccion_documental_ejecucion_id", "intentos_reinspeccion_documental", ["ejecucion_id"])
    op.create_index("ix_intentos_reinspeccion_documental_publicacion_id", "intentos_reinspeccion_documental", ["publicacion_id"])


def downgrade() -> None:
    op.drop_index("ix_intentos_reinspeccion_documental_publicacion_id", table_name="intentos_reinspeccion_documental")
    op.drop_index("ix_intentos_reinspeccion_documental_ejecucion_id", table_name="intentos_reinspeccion_documental")
    op.drop_table("intentos_reinspeccion_documental")
