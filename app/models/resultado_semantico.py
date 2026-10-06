# app\models\resultado_semantico.py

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


class ResultadoSemantico(Base):
    __tablename__ = "resultados_semanticos"

    # =========================================================
    # IDENTIDAD
    # =========================================================

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    ingesta_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "ingestas.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    # =========================================================
    # CONTRATO / MOTOR
    # =========================================================

    contrato_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    backend_nombre: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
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
    # EJECUCIÓN
    # =========================================================

    estado: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
    )

    total_contenidos: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    total_lotes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    metodo_consolidacion: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # =========================================================
    # RESULTADO
    # =========================================================

    resultado: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    metadata_analisis: Mapped[dict | None] = mapped_column(
        JSONB,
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

    ingesta = relationship(
        "Ingesta",
        back_populates="resultados_semanticos",
    )