# app\models\observacion_digital_proyecto.py
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class ObservacionDigitalProyecto(Base):
    __tablename__ = "observaciones_digitales_proyecto"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    proyecto_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    nombre: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    descripcion: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    marco_observacion: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    estado: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="BORRADOR",
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.now,
    )

    actualizado_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    proyecto = relationship(
        "Proyecto",
        back_populates="observaciones_digitales",
    )

    identificadores = relationship(
        "IdentificadorObservacionDigital",
        back_populates="observacion_digital",
        cascade="all, delete-orphan",
    )    

    ejecuciones = relationship(
        "EjecucionObservacionDigital",
        back_populates="observacion_digital",
        cascade="all, delete-orphan",
    )

    publicaciones = relationship(
        "PublicacionDigitalObservada",
        back_populates="observacion_digital",
        cascade="all, delete-orphan",
    )    

    adquisiciones = relationship(
        "AdquisicionObservacionDigital",
        back_populates="observacion",
        passive_deletes="all",
    )
