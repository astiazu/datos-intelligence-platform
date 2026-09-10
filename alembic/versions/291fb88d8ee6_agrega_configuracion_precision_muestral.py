"""agrega configuracion precision muestral

Revision ID: 291fb88d8ee6
Revises: 09a6933de3bb
Create Date: 2026-09-08 20:30:29.605475

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '291fb88d8ee6'
down_revision: Union[str, Sequence[str], None] = '09a6933de3bb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.add_column(
        "investigaciones",
        sa.Column(
            "usar_precision_muestral",
            sa.Boolean(),
            server_default="true",
            nullable=False,
        ),
    )

    op.drop_constraint(
        "ck_investigacion_supuesto_p",
        "investigaciones",
        type_="check",
    )

    op.create_check_constraint(
        "ck_investigacion_supuesto_p",
        "investigaciones",
        "supuesto_p IS NULL OR (supuesto_p > 0 AND supuesto_p < 1)",
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_constraint(
        "ck_investigacion_supuesto_p",
        "investigaciones",
        type_="check",
    )

    op.create_check_constraint(
        "ck_investigacion_supuesto_p",
        "investigaciones",
        "supuesto_p IS NULL OR (supuesto_p >= 0 AND supuesto_p <= 1)",
    )

    op.drop_column(
        "investigaciones",
        "usar_precision_muestral",
    )