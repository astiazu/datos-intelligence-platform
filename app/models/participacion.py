# app/models/participacion.py 
from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import EstadoParticipacion


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Participacion(Base):
    __tablename__ = "participaciones"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    campana_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey(
            "campanas.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    muestra_miembro_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey(
            "muestra_miembros.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    estado: Mapped[EstadoParticipacion] = mapped_column(
        SAEnum(
            EstadoParticipacion,
            native_enum=False,
            name="estado_participacion",
        ),
        nullable=False,
        default=EstadoParticipacion.PENDIENTE,
        index=True,
    )

    intentos_contacto: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    fecha_primer_contacto: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    fecha_inicio: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    fecha_finalizacion: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    motivo_estado: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    referencia_externa: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
    )

    metadatos: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    activo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )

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

    campana = relationship(
        "Campana",
        back_populates="participaciones",
    )

    muestra_miembro = relationship(
        "MuestraMiembro",
        back_populates="participaciones",
    )

    __table_args__ = (
        UniqueConstraint(
            "campana_id",
            "muestra_miembro_id",
            name="uq_participacion_campana_muestra_miembro",
        ),
        CheckConstraint(
            "intentos_contacto >= 0",
            name="ck_participacion_intentos_no_negativos",
        ),
        CheckConstraint(
            """
            fecha_inicio IS NULL
            OR fecha_finalizacion IS NULL
            OR fecha_inicio <= fecha_finalizacion
            """,
            name="ck_participacion_fechas",
        ),
    )

    respuestas = relationship(
        "Respuesta",
        back_populates="participacion",
    )