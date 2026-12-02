import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime, ForeignKey, ForeignKeyConstraint, Index, JSON, String, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class SnapshotMetricaPublicacionDigital(Base):
    """Lectura longitudinal inmutable, independiente de ejecuciones/cortes."""

    __tablename__ = "snapshots_metricas_publicacion_digital"
    __table_args__ = (
        UniqueConstraint(
            "adquisicion_id",
            "publicacion_id",
            "identidad_lectura",
            name="uq_snapshot_metrica_adquisicion_publicacion_identidad",
        ),
        Index(
            "ix_snapshot_metricas_publicacion_observacion",
            "publicacion_id", "observacion_digital_id",
        ),
        Index(
            "ix_snapshot_metricas_adquisicion_observacion",
            "adquisicion_id", "observacion_digital_id",
        ),
        Index(
            "ix_snap_metricas_observacion_id",
            "observacion_digital_id",
        ),
        ForeignKeyConstraint(
            ["publicacion_id", "observacion_digital_id"],
            ["publicaciones_digitales_observadas.id",
             "publicaciones_digitales_observadas.observacion_digital_id"],
            name="fk_snapshot_publicacion_observacion",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["adquisicion_id", "observacion_digital_id"],
            ["adquisiciones_observacion_digital.id",
             "adquisiciones_observacion_digital.observacion_digital_id"],
            name="fk_snapshot_adquisicion_observacion",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    observacion_digital_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "observaciones_digitales_proyecto.id",
            name="fk_snapshot_observacion",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
    publicacion_id: Mapped[uuid.UUID] = mapped_column(
        nullable=False,
        index=True,
    )
    adquisicion_id: Mapped[uuid.UUID] = mapped_column(
        nullable=False,
        index=True,
    )
    identidad_lectura: Mapped[str] = mapped_column(String(1000), nullable=False)
    huella_contenido: Mapped[str] = mapped_column(String(64), nullable=False)
    indicadores: Mapped[dict] = mapped_column(JSON, nullable=False)
    fecha_observada: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fecha_recuperada: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    registrada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    fuente: Mapped[str | None] = mapped_column(String(255))
    procedencia: Mapped[dict | None] = mapped_column(JSON)
    referencias_documentales: Mapped[list | None] = mapped_column(JSON)

    publicacion = relationship("PublicacionDigitalObservada", viewonly=True)
    adquisicion = relationship("AdquisicionObservacionDigital", viewonly=True)
