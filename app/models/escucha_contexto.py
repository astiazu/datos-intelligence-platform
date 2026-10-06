# app\models\escucha_contexto.py

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EscuchaContexto(Base):
    __tablename__ = "escucha_contextos"

    # =========================================================
    # CLAVE COMPUESTA
    # =========================================================

    escucha_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "escuchas.id",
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
    # INFORMACIÓN DE LA RELACIÓN
    # =========================================================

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

    escucha = relationship(
        "Escucha",
        back_populates="contextos_fuente",
    )

    contexto = relationship(
        "ContextoFuente",
        back_populates="escuchas",
    )