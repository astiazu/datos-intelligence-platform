# app\models\contexto_inicial_proyecto.py

import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class ContextoInicialProyecto(Base):
    __tablename__ = "contextos_iniciales_proyecto"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    proyecto_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("proyectos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    estado: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="BORRADOR",
    )

    objeto_analisis: Mapped[str] = mapped_column(
        String(300),
        nullable=False,
    )

    ambito: Mapped[str | None] = mapped_column(
        String(300),
        nullable=True,
    )

    proposito: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    sintesis: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    informe_estructurado: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.now,
    )

    aprobado_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    proyecto = relationship(
        "Proyecto",
        back_populates="contextos_iniciales",
    )

    fuentes = relationship(
        "FuenteContextoProyecto",
        back_populates="contexto",
        cascade="all, delete-orphan",
    )

    hallazgos = relationship(
        "HallazgoContextoProyecto",
        back_populates="contexto",
        cascade="all, delete-orphan",
    )

    planes_investigacion = relationship(
        "PlanInvestigacionContexto",
        back_populates="contexto",
        cascade="all, delete-orphan",
    )    