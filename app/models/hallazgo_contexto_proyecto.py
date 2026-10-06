# app\models\hallazgo_contexto_proyecto.py
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.fuente_contexto_proyecto import (
    hallazgo_fuente_contexto,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class HallazgoContextoProyecto(Base):
    __tablename__ = "hallazgos_contexto_proyecto"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    contexto_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "contextos_iniciales_proyecto.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    contenido: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    categoria: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    incertidumbre: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    contexto = relationship(
        "ContextoInicialProyecto",
        back_populates="hallazgos",
    )

    fuentes = relationship(
        "FuenteContextoProyecto",
        secondary=hallazgo_fuente_contexto,
        back_populates="hallazgos",
    )