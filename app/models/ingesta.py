# app/models/ingesta.py

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import (
    CompletitudFuente,
    EstadoExtraccionArchivo,
    EstadoIngesta,
    MetodoIngesta,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Ingesta(Base):
    __tablename__ = "ingestas"

    # =========================================================
    # IDENTIDAD
    # =========================================================

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    contexto_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "contextos_fuente.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    # =========================================================
    # INGESTA
    # =========================================================

    metodo: Mapped[MetodoIngesta] = mapped_column(
        Enum(
            MetodoIngesta,
            name="metodo_ingesta",
            native_enum=False,
        ),
        nullable=False,
        index=True,
    )

    fecha_captura: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    # =========================================================
    # ARCHIVO / PROCEDENCIA
    # =========================================================

    archivo_nombre: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    archivo_hash: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
        index=True,
    )

    archivo_referencia: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    parser: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    parser_version: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    # =========================================================
    # ESTADO Y CALIDAD DE CAPTURA
    # =========================================================

    estado: Mapped[EstadoIngesta] = mapped_column(
        Enum(
            EstadoIngesta,
            name="estado_ingesta",
            native_enum=False,
        ),
        nullable=False,
        default=EstadoIngesta.PENDIENTE,
        index=True,
    )

    extraccion_archivo: Mapped[EstadoExtraccionArchivo] = mapped_column(
        Enum(
            EstadoExtraccionArchivo,
            name="estado_extraccion_archivo",
            native_enum=False,
        ),
        nullable=False,
        default=EstadoExtraccionArchivo.NO_APLICA,
    )

    completitud_fuente: Mapped[CompletitudFuente] = mapped_column(
        Enum(
            CompletitudFuente,
            name="completitud_fuente",
            native_enum=False,
        ),
        nullable=False,
        default=CompletitudFuente.NO_VERIFICADA,
    )

    cantidad_registros: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    metadata_ingesta: Mapped[dict | None] = mapped_column(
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

    contexto = relationship(
        "ContextoFuente",
        back_populates="ingestas",
    )

    contenidos = relationship(
        "Contenido",
        back_populates="ingesta",
    )

    resultados_semanticos = relationship(
        "ResultadoSemantico",
        back_populates="ingesta",
        cascade="all, delete-orphan",
    )    