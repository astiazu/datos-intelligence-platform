import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String

from app.models.base import Base
from sqlalchemy.orm import Mapped, mapped_column, relationship

class Cliente(Base):
    __tablename__ = "clientes"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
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

    activo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.now,
    )

    proyectos = relationship(
    "Proyecto",
    back_populates="cliente",
    )

    contactos = relationship(
    "Contacto",
    back_populates="cliente",
    )

    usuarios = relationship(
        "UsuarioCliente",
        back_populates="cliente",
    )

    fuentes = relationship(
        "Fuente",
        back_populates="cliente",
    )