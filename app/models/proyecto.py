# app\models\proyecto.py

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Proyecto(Base):
    __tablename__ = "proyectos"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    cliente_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("clientes.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    nombre: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )

    descripcion: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    marco_analisis: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.now,
    )

    cliente = relationship(
        "Cliente",
        back_populates="proyectos",
    )

    investigaciones = relationship(
    "Investigacion",
    back_populates="proyecto",
    )

    escuchas = relationship(
        "Escucha",
        back_populates="proyecto",
    )

    contextos_iniciales = relationship(
        "ContextoInicialProyecto",
        back_populates="proyecto",
        cascade="all, delete-orphan",
    )    

    observaciones_digitales = relationship(
        "ObservacionDigitalProyecto",
        back_populates="proyecto",
        cascade="all, delete-orphan",
    )    