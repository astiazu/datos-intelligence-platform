# app\models\identificador_observacion_digital.py

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class IdentificadorObservacionDigital(Base):
    __tablename__ = "identificadores_observacion_digital"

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

    tipo: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    valor: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    plataforma: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    origen: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="MANUAL",
    )

    confianza: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    verificado: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    activo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    observacion_digital = relationship(
        "ObservacionDigitalProyecto",
        back_populates="identificadores",
    )