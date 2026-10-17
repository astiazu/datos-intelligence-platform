# app\models\evidencia_digital.py

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EvidenciaDigital(Base):
    __tablename__ = "evidencias_digitales"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    publicacion_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "publicaciones_digitales_observadas.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    ejecucion_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "ejecuciones_observacion_digital.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    tipo: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    contenido: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    autor_publico: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    external_id: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    origen_adquisicion: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    archivo_origen: Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True,
    )

    contenido_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    incorporado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    publicacion = relationship(
        "PublicacionDigitalObservada",
        back_populates="evidencias",
    )
