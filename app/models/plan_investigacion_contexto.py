# app\models\plan_investigacion_contexto.py

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class PlanInvestigacionContexto(Base):
    __tablename__ = "planes_investigacion_contexto"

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

    estado: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="BORRADOR",
    )

    proveedor: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    modelo: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    objetivo: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    preguntas: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    ejes: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    criterios_fuente: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    exclusiones: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    contexto = relationship(
        "ContextoInicialProyecto",
        back_populates="planes_investigacion",
    )