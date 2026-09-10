# app/models/campana.py
from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import CanalCampana, EstadoCampana


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Campana(Base):
    __tablename__ = "campanas"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    investigacion_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey(
            "investigaciones.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    muestra_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey(
            "muestras.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    encuesta_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey(
            "encuestas.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    nombre: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    codigo: Mapped[str | None] = mapped_column(
        String(80),
        nullable=True,
    )

    estado: Mapped[EstadoCampana] = mapped_column(
        SAEnum(
            EstadoCampana,
            native_enum=False,
            name="estado_campana",
        ),
        nullable=False,
        default=EstadoCampana.BORRADOR,
        index=True,
    )

    canal: Mapped[CanalCampana] = mapped_column(
        SAEnum(
            CanalCampana,
            native_enum=False,
            name="canal_campana",
        ),
        nullable=False,
        index=True,
    )

    descripcion: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    mensaje_invitacion: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    instrucciones_campo: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    configuracion: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    fecha_inicio_planificada: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    fecha_fin_planificada: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    fecha_inicio_real: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    fecha_fin_real: Mapped[datetime | None] = mapped_column(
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

    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    investigacion = relationship(
        "Investigacion",
        back_populates="campanas",
    )

    muestra = relationship(
        "Muestra",
        back_populates="campanas",
    )

    encuesta = relationship(
        "Encuesta",
        back_populates="campanas",
    )

    __table_args__ = (
        UniqueConstraint(
            "investigacion_id",
            "nombre",
            name="uq_campana_investigacion_nombre",
        ),
        UniqueConstraint(
            "investigacion_id",
            "codigo",
            name="uq_campana_investigacion_codigo",
        ),
        CheckConstraint(
            """
            fecha_inicio_planificada IS NULL
            OR fecha_fin_planificada IS NULL
            OR fecha_inicio_planificada <= fecha_fin_planificada
            """,
            name="ck_campana_fechas_planificadas",
        ),
        CheckConstraint(
            """
            fecha_inicio_real IS NULL
            OR fecha_fin_real IS NULL
            OR fecha_inicio_real <= fecha_fin_real
            """,
            name="ck_campana_fechas_reales",
        ),
    )

    # Relaciones

    participaciones = relationship(
        "Participacion",
        back_populates="campana",
    )