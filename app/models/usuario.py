import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum as SAEnum, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import TipoUsuario


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
        index=True,
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    nombres: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
    )

    apellido: Mapped[str | None] = mapped_column(
        String(120),
        nullable=True,
    )

    tipo: Mapped[TipoUsuario] = mapped_column(
        SAEnum(
            TipoUsuario,
            native_enum=False,
            name="tipo_usuario",
        ),
        nullable=False,
        default=TipoUsuario.USUARIO,
        server_default=TipoUsuario.USUARIO.value,
    )

    activo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    clientes = relationship(
        "UsuarioCliente",
        back_populates="usuario",
    )