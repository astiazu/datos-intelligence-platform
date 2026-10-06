# app\models\presentacion_contextual.py
# app/models/presentacion_contextual.py

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class PresentacionContextual(Base):
    __tablename__ = "presentaciones_contextuales"

    # =========================================================
    # IDENTIDAD
    # =========================================================

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    escucha_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "escuchas.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    ingesta_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "ingestas.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    resultado_semantico_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "resultados_semanticos.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    # =========================================================
    # CONTRATO CONTEXTUAL
    # =========================================================

    contrato_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    marco_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
    )

    marco_snapshot: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # =========================================================
    # EJECUCIÓN
    # =========================================================

    estado: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
    )

    total_evidencias: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    total_procesadas: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # =========================================================
    # RESULTADO / PROGRESO
    # =========================================================

    contexto_interpretado: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    clasificaciones: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    metadata_presentacion: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # =========================================================
    # PROVEEDOR
    # =========================================================

    backend_nombre: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    backend_version: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    modelo: Mapped[str | None] = mapped_column(
        String(100),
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

    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    # =========================================================
    # RELACIONES
    # =========================================================

    escucha = relationship(
        "Escucha",
    )

    ingesta = relationship(
        "Ingesta",
    )

    resultado_semantico = relationship(
        "ResultadoSemantico",
    )