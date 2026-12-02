# app\models\publicacion_digital_observada.py

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class PublicacionDigitalObservada(Base):
    __tablename__ = "publicaciones_digitales_observadas"

    __table_args__ = (
        UniqueConstraint(
            "plataforma",
            "external_id",
            name="uq_publicacion_digital_plataforma_external_id",
        ),
        UniqueConstraint(
            "id",
            "observacion_digital_id",
            name="uq_publicacion_digital_id_observacion",
        ),
    )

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

    plataforma: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    external_id: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    url_canonica: Mapped[str | None] = mapped_column(
        String(2000),
        nullable=True,
    )

    autor: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    cuenta: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    tipo_publicacion: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    tipo_aparicion: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    titulo: Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True,
    )

    contenido: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    publicado_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    primera_observacion_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    ultima_observacion_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    observacion_digital = relationship(
        "ObservacionDigitalProyecto",
        back_populates="publicaciones",
    )

    metricas = relationship(
        "MetricaPublicacionDigital",
        back_populates="publicacion",
        cascade="all, delete-orphan",
    )

    evidencias = relationship(
        "EvidenciaDigital",
        back_populates="publicacion",
        cascade="all, delete-orphan",
    )    
