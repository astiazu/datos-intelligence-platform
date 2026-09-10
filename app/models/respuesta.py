# app/models/respuesta.py 
from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Respuesta(Base):
    __tablename__ = "respuestas"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    participacion_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey(
            "participaciones.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    pregunta_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey(
            "preguntas.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    valor_texto: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    valor_numerico: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    valor_booleano: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    participacion = relationship(
        "Participacion",
        back_populates="respuestas",
    )

    pregunta = relationship(
        "Pregunta",
        back_populates="respuestas",
    )

    opciones = relationship(
        "RespuestaOpcion",
        back_populates="respuesta",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint(
            "participacion_id",
            "pregunta_id",
            name="uq_respuesta_participacion_pregunta",
        ),
    )


class RespuestaOpcion(Base):
    __tablename__ = "respuesta_opciones"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    respuesta_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey(
            "respuestas.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    opcion_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey(
            "pregunta_opciones.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    respuesta = relationship(
        "Respuesta",
        back_populates="opciones",
    )

    opcion = relationship(
        "PreguntaOpcion",
        back_populates="respuestas_seleccionadas",
    )

    __table_args__ = (
        UniqueConstraint(
            "respuesta_id",
            "opcion_id",
            name="uq_respuesta_opcion",
        ),
    )