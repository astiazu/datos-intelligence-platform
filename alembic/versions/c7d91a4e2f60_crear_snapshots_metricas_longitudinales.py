"""Crear snapshots longitudinales de metricas digitales.

Revision ID: c7d91a4e2f60
Revises: a61f0e2b93c7
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c7d91a4e2f60"
down_revision: Union[str, Sequence[str], None] = "a61f0e2b93c7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_publicacion_digital_id_observacion",
        "publicaciones_digitales_observadas",
        ["id", "observacion_digital_id"],
    )
    op.create_unique_constraint(
        "uq_adquisicion_id_observacion",
        "adquisiciones_observacion_digital",
        ["id", "observacion_digital_id"],
    )
    op.create_table(
        "snapshots_metricas_publicacion_digital",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("observacion_digital_id", sa.Uuid(), nullable=False),
        sa.Column("publicacion_id", sa.Uuid(), nullable=False),
        sa.Column("adquisicion_id", sa.Uuid(), nullable=False),
        sa.Column("identidad_lectura", sa.String(length=1000), nullable=False),
        sa.Column("huella_contenido", sa.String(length=64), nullable=False),
        sa.Column("indicadores", sa.JSON(), nullable=False),
        sa.Column("fecha_observada", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fecha_recuperada", sa.DateTime(timezone=True), nullable=True),
        sa.Column("registrada_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fuente", sa.String(length=255), nullable=True),
        sa.Column("procedencia", sa.JSON(), nullable=True),
        sa.Column("referencias_documentales", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["observacion_digital_id"], ["observaciones_digitales_proyecto.id"],
            name="fk_snapshot_observacion",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["publicacion_id", "observacion_digital_id"],
            ["publicaciones_digitales_observadas.id",
             "publicaciones_digitales_observadas.observacion_digital_id"],
            name="fk_snapshot_publicacion_observacion",
            onupdate="RESTRICT", ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["adquisicion_id", "observacion_digital_id"],
            ["adquisiciones_observacion_digital.id",
             "adquisiciones_observacion_digital.observacion_digital_id"],
            name="fk_snapshot_adquisicion_observacion",
            onupdate="RESTRICT", ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "adquisicion_id", "publicacion_id", "identidad_lectura",
            name="uq_snapshot_metrica_adquisicion_publicacion_identidad",
        ),
    )
    op.create_index(
        "ix_snap_metricas_observacion_id",
        "snapshots_metricas_publicacion_digital", ["observacion_digital_id"],
    )
    op.create_index(
        "ix_snapshots_metricas_publicacion_digital_publicacion_id",
        "snapshots_metricas_publicacion_digital", ["publicacion_id"],
    )
    op.create_index(
        "ix_snapshots_metricas_publicacion_digital_adquisicion_id",
        "snapshots_metricas_publicacion_digital", ["adquisicion_id"],
    )
    op.create_index(
        "ix_snapshot_metricas_publicacion_observacion",
        "snapshots_metricas_publicacion_digital",
        ["publicacion_id", "observacion_digital_id"],
    )
    op.create_index(
        "ix_snapshot_metricas_adquisicion_observacion",
        "snapshots_metricas_publicacion_digital",
        ["adquisicion_id", "observacion_digital_id"],
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute("""
            CREATE FUNCTION impedir_mutacion_snapshot_metrica() RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'Longitudinal metric snapshots are append-only';
            END;
            $$ LANGUAGE plpgsql
        """)
        op.execute("""
            CREATE TRIGGER trg_snapshots_metricas_append_only
            BEFORE UPDATE OR DELETE ON snapshots_metricas_publicacion_digital
            FOR EACH ROW EXECUTE FUNCTION impedir_mutacion_snapshot_metrica()
        """)


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP TRIGGER trg_snapshots_metricas_append_only ON snapshots_metricas_publicacion_digital")
        op.execute("DROP FUNCTION impedir_mutacion_snapshot_metrica()")
    op.drop_index("ix_snapshots_metricas_publicacion_digital_adquisicion_id", table_name="snapshots_metricas_publicacion_digital")
    op.drop_index("ix_snapshots_metricas_publicacion_digital_publicacion_id", table_name="snapshots_metricas_publicacion_digital")
    op.drop_index("ix_snap_metricas_observacion_id", table_name="snapshots_metricas_publicacion_digital")
    op.drop_index("ix_snapshot_metricas_publicacion_observacion", table_name="snapshots_metricas_publicacion_digital")
    op.drop_index("ix_snapshot_metricas_adquisicion_observacion", table_name="snapshots_metricas_publicacion_digital")
    op.drop_table("snapshots_metricas_publicacion_digital")
    op.drop_constraint(
        "uq_adquisicion_id_observacion", "adquisiciones_observacion_digital",
        type_="unique",
    )
    op.drop_constraint(
        "uq_publicacion_digital_id_observacion", "publicaciones_digitales_observadas",
        type_="unique",
    )
