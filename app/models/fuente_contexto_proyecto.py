import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    ForeignKey,
    String,
    Table,
    Column,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


hallazgo_fuente_contexto = Table(
    "hallazgo_fuente_contexto",
    Base.metadata,
    Column(
        "hallazgo_id",
        ForeignKey(
            "hallazgos_contexto_proyecto.id",
            ondelete="CASCADE",
        ),
        primary_key=True,
    ),
    Column(
        "fuente_id",
        ForeignKey(
            "fuentes_contexto_proyecto.id",
            ondelete="CASCADE",
        ),
        primary_key=True,
    ),
)


class FuenteContextoProyecto(Base):
    __tablename__ = "fuentes_contexto_proyecto"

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

    url: Mapped[str] = mapped_column(
        String(2000),
        nullable=False,
    )

    titulo: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    tipo: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    publicado_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    consultado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    metadatos: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    contexto = relationship(
        "ContextoInicialProyecto",
        back_populates="fuentes",
    )

    hallazgos = relationship(
        "HallazgoContextoProyecto",
        secondary=hallazgo_fuente_contexto,
        back_populates="fuentes",
    )