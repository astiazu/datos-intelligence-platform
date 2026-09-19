# app/models/actor_fuente.py

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    String,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ActorFuente(Base):
    __tablename__ = "actores_fuente"

    # =========================================================
    # IDENTIDAD INTERNA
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
    # IDENTIDAD OBSERVADA EN LA FUENTE
    # =========================================================

    id_externo: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )

    nombre_visible: Mapped[str | None] = mapped_column(
        String(300),
        nullable=True,
        index=True,
    )

    clave_normalizada: Mapped[str | None] = mapped_column(
        String(300),
        nullable=True,
        index=True,
    )

    metadata_original: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # =========================================================
    # APARICIONES
    # =========================================================

    primera_aparicion: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    ultima_aparicion: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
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
        back_populates="actores",
    )

    contenidos = relationship(
        "Contenido",
        back_populates="actor_fuente",
    )