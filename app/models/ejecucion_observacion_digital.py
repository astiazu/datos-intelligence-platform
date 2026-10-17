# app\models\ejecucion_observacion_digital.py

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EjecucionObservacionDigital(Base):
    __tablename__ = "ejecuciones_observacion_digital"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    observacion_digital_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "observaciones_digitales_proyecto.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    numero_corte: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    fecha_desde: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    fecha_hasta: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    estado: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="PENDIENTE",
    )

    marco_snapshot: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
    )

    identidad_snapshot: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
    )

    iniciada_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    finalizada_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    observacion_digital = relationship(
        "ObservacionDigitalProyecto",
        back_populates="ejecuciones",
    )

    fuentes = relationship(
        "FuenteObservacionDigital",
        back_populates="ejecucion",
        cascade="all, delete-orphan",
    )    