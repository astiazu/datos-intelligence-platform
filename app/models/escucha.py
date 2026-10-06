# app\models\escucha.py

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Escucha(Base):
    __tablename__ = "escuchas"

    # =========================================================
    # IDENTIDAD
    # =========================================================
    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    
    cliente_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "clientes.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    proyecto_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(
            "proyectos.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    # =========================================================
    # DESCRIPCIÓN
    # =========================================================

    nombre: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )

    descripcion: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    marco_analisis: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    # =========================================================
    # ESTADO
    # =========================================================

    activo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )

    # =========================================================
    # AUDITORÍA
    # =========================================================

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    # =========================================================
    # RELACIONES
    # =========================================================

    cliente = relationship(
        "Cliente",
    )
        
    proyecto = relationship(
        "Proyecto",
        back_populates="escuchas",
    )

    contextos_fuente = relationship(
        "EscuchaContexto",
        back_populates="escucha",
    )