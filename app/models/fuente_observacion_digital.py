# app\models\fuente_observacion_digital.py

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class FuenteObservacionDigital(Base):
    __tablename__ = "fuentes_observacion_digital"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    ejecucion_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "ejecuciones_observacion_digital.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    plataforma: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    provider: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    estado: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="NO_CONFIGURADA",
    )

    capacidades: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    detalle_cobertura: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    mensaje_estado: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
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

    ejecucion = relationship(
        "EjecucionObservacionDigital",
        back_populates="fuentes",
    )