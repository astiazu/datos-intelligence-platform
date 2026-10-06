"""escucha pertenece a cliente y proyecto opcional

Revision ID: 9e729faf31cb
Revises: 92a961e78b10
Create Date: 2026-09-23 11:50:44.392012

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9e729faf31cb'
down_revision: Union[str, Sequence[str], None] = '92a961e78b10'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Escucha pasa a pertenecer al Cliente y Proyecto se vuelve opcional."""

    # 1. Agregar cliente_id temporalmente nullable.
    # Las escuchas existentes todavía no tienen este valor.
    op.add_column(
        "escuchas",
        sa.Column(
            "cliente_id",
            sa.Uuid(),
            nullable=True,
        ),
    )

    # 2. Crear la FK al Cliente.
    op.create_foreign_key(
        "escuchas_cliente_id_fkey",
        "escuchas",
        "clientes",
        ["cliente_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    # 3. Recuperar el Cliente de cada Escucha existente
    # a través del Proyecto al que pertenecía.
    op.execute(
        """
        UPDATE escuchas AS e
        SET cliente_id = p.cliente_id
        FROM proyectos AS p
        WHERE e.proyecto_id = p.id
          AND e.cliente_id IS NULL
        """
    )

    # 4. Ya migrados los datos existentes,
    # cliente_id pasa a ser obligatorio.
    op.alter_column(
        "escuchas",
        "cliente_id",
        existing_type=sa.Uuid(),
        nullable=False,
    )

    # 5. Índice para consultas por Cliente.
    op.create_index(
        op.f("ix_escuchas_cliente_id"),
        "escuchas",
        ["cliente_id"],
        unique=False,
    )

    # 6. Proyecto deja de ser obligatorio.
    op.alter_column(
        "escuchas",
        "proyecto_id",
        existing_type=sa.UUID(),
        nullable=True,
    )

    # 7. Cambiar semántica de borrado del Proyecto:
    # CASCADE -> SET NULL.
    op.drop_constraint(
        "escuchas_proyecto_id_fkey",
        "escuchas",
        type_="foreignkey",
    )

    op.create_foreign_key(
        "escuchas_proyecto_id_fkey",
        "escuchas",
        "proyectos",
        ["proyecto_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    """
    Volver al modelo anterior.

    Solo es posible si todas las escuchas están asociadas
    nuevamente a un Proyecto.
    """

    # No inventamos un Proyecto para una Escucha exploratoria.
    # Si existen escuchas sin proyecto, el downgrade se detiene.
    connection = op.get_bind()

    escuchas_sin_proyecto = connection.execute(
        sa.text(
            """
            SELECT COUNT(*)
            FROM escuchas
            WHERE proyecto_id IS NULL
            """
        )
    ).scalar_one()

    if escuchas_sin_proyecto:
        raise RuntimeError(
            "No se puede revertir la migración: existen escuchas "
            "sin proyecto asociado."
        )

    # Restaurar FK anterior de Proyecto.
    op.drop_constraint(
        "escuchas_proyecto_id_fkey",
        "escuchas",
        type_="foreignkey",
    )

    op.create_foreign_key(
        "escuchas_proyecto_id_fkey",
        "escuchas",
        "proyectos",
        ["proyecto_id"],
        ["id"],
        ondelete="CASCADE",
    )

    # Proyecto vuelve a ser obligatorio.
    op.alter_column(
        "escuchas",
        "proyecto_id",
        existing_type=sa.UUID(),
        nullable=False,
    )

    # Eliminar infraestructura de Cliente.
    op.drop_index(
        op.f("ix_escuchas_cliente_id"),
        table_name="escuchas",
    )

    op.drop_constraint(
        "escuchas_cliente_id_fkey",
        "escuchas",
        type_="foreignkey",
    )

    op.drop_column(
        "escuchas",
        "cliente_id",
    )