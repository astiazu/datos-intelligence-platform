# app/models/investigacion_contexto.py

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import RolContextoInvestigacion


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class InvestigacionContexto(Base):
    __tablename__ = "investigacion_contextos"

    # =========================================================
    # CLAVE COMPUESTA
    # =========================================================

    investigacion_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "investigaciones.id",
            ondelete="CASCADE",
        ),
        primary_key=True,
    )

    contexto_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "contextos_fuente.id",
            ondelete="CASCADE",
        ),
        primary_key=True,
    )

    # =========================================================
    # FUNCIÓN DEL CONTEXTO DENTRO DE LA INVESTIGACIÓN
    # =========================================================

    rol: Mapped[RolContextoInvestigacion | None] = mapped_column(
        Enum(
            RolContextoInvestigacion,
            name="rol_contexto_investigacion",
            native_enum=False,
        ),
        nullable=True,
    )

    notas: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # =========================================================
    # AUDITORÍA
    # =========================================================

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    # =========================================================
    # RELACIONES
    # =========================================================

    investigacion = relationship(
        "Investigacion",
        back_populates="contextos_fuente",
    )

    contexto = relationship(
        "ContextoFuente",
        back_populates="investigaciones",
    )