# app/models/contexto_fuente.py

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import TipoContextoFuente


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ContextoFuente(Base):
    __tablename__ = "contextos_fuente"

    # =========================================================
    # IDENTIDAD
    # =========================================================

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    fuente_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "fuentes.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    # =========================================================
    # CLASIFICACIÓN
    # =========================================================

    tipo: Mapped[TipoContextoFuente] = mapped_column(
        Enum(
            TipoContextoFuente,
            name="tipo_contexto_fuente",
            native_enum=False,
        ),
        nullable=False,
        index=True,
    )

    # =========================================================
    # DESCRIPCIÓN DATOS
    # =========================================================

    titulo: Mapped[str | None] = mapped_column(
        String(300),
        nullable=True,
    )

    descripcion: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # =========================================================
    # EVIDENCIA ORIGINAL
    # =========================================================

    contenido_original: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    url_origen: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    id_externo: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )

    fecha_origen: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )

    metadata_original: Mapped[dict | None] = mapped_column(
        JSONB,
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

    fuente = relationship(
        "Fuente",
        back_populates="contextos",
    )

    ingestas = relationship(
        "Ingesta",
        back_populates="contexto",
    )

    contenidos = relationship(
        "Contenido",
        back_populates="contexto",
    )

    investigaciones = relationship(
        "InvestigacionContexto",
        back_populates="contexto",
    )

    escuchas = relationship(
        "EscuchaContexto",
        back_populates="contexto",
    )    