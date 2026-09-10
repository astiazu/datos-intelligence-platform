# Datos_Intelligence_v2\app\models\universo.py
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    CheckConstraint,
)

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import EstadoUniverso


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class UniversoSnapshot(Base):
    __tablename__ = "universos_snapshot"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    investigacion_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "investigaciones.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    nombre: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )

    estado: Mapped[EstadoUniverso] = mapped_column(
        SAEnum(
            EstadoUniverso,
            native_enum=False,
            name="estado_universo",
        ),
        nullable=False,
        default=EstadoUniverso.BORRADOR,
        index=True,
    )

    # Reglas utilizadas para determinar elegibilidad.
    criterios_aplicados: Mapped[dict | list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    fuentes_utilizadas: Mapped[dict | list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    total_evaluados: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    total_elegibles: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    total_excluidos: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    cobertura_variables: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    advertencias: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    observaciones: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    congelado_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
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

    investigacion = relationship(
        "Investigacion",
        back_populates="universos",
    )

    miembros = relationship(
        "UniversoMiembro",
        back_populates="universo",
    )

    __table_args__ = (
        UniqueConstraint(
            "investigacion_id",
            "version",
            name="uq_universo_investigacion_version",
        ),
        CheckConstraint(
            "version > 0",
            name="ck_universo_version_positiva",
        ),
        CheckConstraint(
            "total_evaluados >= 0",
            name="ck_universo_total_evaluados_no_negativo",
        ),
        CheckConstraint(
            "total_elegibles >= 0",
            name="ck_universo_total_elegibles_no_negativo",
        ),
        CheckConstraint(
            "total_excluidos >= 0",
            name="ck_universo_total_excluidos_no_negativo",
        ),
    )


class UniversoMiembro(Base):
    __tablename__ = "universo_miembros"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    universo_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "universos_snapshot.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    contacto_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "contactos.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    elegible: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    motivo_exclusion: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    # Snapshot analítico del contacto en ese momento.
    #
    # NO guardaremos aquí teléfono, DNI, email, nombre, etc.
    atributos_snapshot: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    universo = relationship(
        "UniversoSnapshot",
        back_populates="miembros",
    )

    contacto = relationship(
        "Contacto",
    )

    __table_args__ = (
        UniqueConstraint(
            "universo_id",
            "contacto_id",
            name="uq_universo_miembro_contacto",
        ),
    )
