# app/models/contenido.py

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
from app.models.enums import (
    ConfianzaExtraccion,
    TipoContenidoFuente,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Contenido(Base):
    __tablename__ = "contenidos"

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
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    contexto_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "contextos_fuente.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    actor_fuente_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(
            "actores_fuente.id",
            ondelete="RESTRICT",
        ),
        nullable=True,
        index=True,
    )

    contenido_padre_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(
            "contenidos.id",
            ondelete="RESTRICT",
        ),
        nullable=True,
        index=True,
    )

    id_externo: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )

    # =========================================================
    # TIPO
    # =========================================================

    tipo: Mapped[TipoContenidoFuente] = mapped_column(
        Enum(
            TipoContenidoFuente,
            name="tipo_contenido_fuente",
            native_enum=False,
        ),
        nullable=False,
        index=True,
    )

    # =========================================================
    # EVIDENCIA ORIGINAL
    # =========================================================

    autor_visible_original: Mapped[str | None] = mapped_column(
        String(300),
        nullable=True,
    )

    responde_a_visible: Mapped[str | None] = mapped_column(
        String(300),
        nullable=True,
    )

    texto_original: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    fecha_origen: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )

    fecha_visible_original: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    interacciones: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    editado: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    truncado: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    confianza_extraccion: Mapped[ConfianzaExtraccion] = mapped_column(
        Enum(
            ConfianzaExtraccion,
            name="confianza_extraccion",
            native_enum=False,
        ),
        nullable=False,
        default=ConfianzaExtraccion.NO_DETERMINADA,
    )

    metadata_original: Mapped[dict | None] = mapped_column(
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

    # =========================================================
    # RELACIONES
    # =========================================================

    ingesta = relationship(
        "Ingesta",
        back_populates="contenidos",
    )

    contexto = relationship(
        "ContextoFuente",
        back_populates="contenidos",
    )

    actor_fuente = relationship(
        "ActorFuente",
        back_populates="contenidos",
    )

    padre = relationship(
        "Contenido",
        remote_side="Contenido.id",
        back_populates="respuestas",
    )

    respuestas = relationship(
        "Contenido",
        back_populates="padre",
    )