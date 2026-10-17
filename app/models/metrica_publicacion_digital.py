# app\models\metrica_publicacion_digital.py

import uuid
from datetime import datetime, timezone

from sqlalchemy import BigInteger, DateTime, ForeignKey, JSON, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class MetricaPublicacionDigital(Base):
    __tablename__ = "metricas_publicacion_digital"

    __table_args__ = (
        UniqueConstraint(
            "publicacion_id",
            "ejecucion_id",
            name="uq_metrica_publicacion_ejecucion",
        ),
    )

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

    reacciones: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
    )

    comentarios_informados: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
    )

    compartidos: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
    )

    vistas: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
    )

    otras_metricas: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    observado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    publicacion = relationship(
        "PublicacionDigitalObservada",
        back_populates="metricas",
    )