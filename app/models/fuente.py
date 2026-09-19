# app/models/fuente.py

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
from app.models.enums import CanalFuente, TipoFuente


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Fuente(Base):
    __tablename__ = "fuentes"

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

    nombre: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )

    descripcion: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # =========================================================
    # CLASIFICACIÓN
    # =========================================================

    tipo: Mapped[TipoFuente] = mapped_column(
        Enum(
            TipoFuente,
            name="tipo_fuente",
            native_enum=False,
        ),
        nullable=False,
        index=True,
    )

    canal: Mapped[CanalFuente] = mapped_column(
        Enum(
            CanalFuente,
            name="canal_fuente",
            native_enum=False,
        ),
        nullable=False,
        index=True,
    )

    # =========================================================
    # CONFIGURACIÓN
    # =========================================================

    configuracion: Mapped[dict | None] = mapped_column(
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

    cliente = relationship(
        "Cliente",
        back_populates="fuentes",
    )

    contextos = relationship(
        "ContextoFuente",
        back_populates="fuente",
    )

    actores = relationship(
        "ActorFuente",
        back_populates="fuente",
    )  