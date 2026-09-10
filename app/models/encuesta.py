# app/models/encuesta.py
from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import EstadoEncuesta, TipoPregunta


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Encuesta(Base):
    __tablename__ = "encuestas"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    investigacion_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey(
            "investigaciones.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    nombre: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )

    estado: Mapped[EstadoEncuesta] = mapped_column(
        SAEnum(
            EstadoEncuesta,
            native_enum=False,
            name="estado_encuesta",
        ),
        nullable=False,
        default=EstadoEncuesta.BORRADOR,
        index=True,
    )

    titulo_publico: Mapped[str | None] = mapped_column(
        String(300),
        nullable=True,
    )

    descripcion: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    introduccion: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    texto_consentimiento: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    mensaje_final: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    configuracion: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    congelada_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    activo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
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

    investigacion = relationship(
        "Investigacion",
        back_populates="encuestas",
    )

    secciones = relationship(
        "EncuestaSeccion",
        back_populates="encuesta",
        order_by="EncuestaSeccion.orden",
    )

    preguntas = relationship(
        "Pregunta",
        back_populates="encuesta",
        order_by="Pregunta.orden",
    )

    __table_args__ = (
        UniqueConstraint(
            "investigacion_id",
            "nombre",
            "version",
            name="uq_encuesta_investigacion_nombre_version",
        ),
        CheckConstraint(
            "version > 0",
            name="ck_encuesta_version_positiva",
        ),
    )
    campanas = relationship(
        "Campana",
        back_populates="encuesta",
    )


class EncuestaSeccion(Base):
    __tablename__ = "encuesta_secciones"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    encuesta_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey(
            "encuestas.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    titulo: Mapped[str] = mapped_column(
        String(250),
        nullable=False,
    )

    descripcion: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    orden: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    activo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    encuesta = relationship(
        "Encuesta",
        back_populates="secciones",
    )

    preguntas = relationship(
        "Pregunta",
        back_populates="seccion",
        order_by="Pregunta.orden",
    )

    __table_args__ = (
        UniqueConstraint(
            "encuesta_id",
            "orden",
            name="uq_encuesta_seccion_orden",
        ),
        CheckConstraint(
            "orden > 0",
            name="ck_encuesta_seccion_orden_positivo",
        ),
    )


class Pregunta(Base):
    __tablename__ = "preguntas"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    encuesta_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey(
            "encuestas.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    seccion_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey(
            "encuesta_secciones.id",
            ondelete="RESTRICT",
        ),
        nullable=True,
        index=True,
    )

    codigo: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    texto: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    tipo: Mapped[TipoPregunta] = mapped_column(
        SAEnum(
            TipoPregunta,
            native_enum=False,
            name="tipo_pregunta",
        ),
        nullable=False,
    )

    orden: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    obligatoria: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    ayuda: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    aleatorizar_opciones: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    min_selecciones: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    max_selecciones: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    valor_min: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    valor_max: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    configuracion: Mapped[dict | None] = mapped_column(
        JSONB,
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
        default=utc_now,
    )

    encuesta = relationship(
        "Encuesta",
        back_populates="preguntas",
    )

    seccion = relationship(
        "EncuestaSeccion",
        back_populates="preguntas",
    )

    opciones = relationship(
        "PreguntaOpcion",
        back_populates="pregunta",
        order_by="PreguntaOpcion.orden",
    )

    __table_args__ = (
        UniqueConstraint(
            "encuesta_id",
            "orden",
            name="uq_pregunta_encuesta_orden",
        ),
        CheckConstraint(
            "orden > 0",
            name="ck_pregunta_orden_positivo",
        ),
        CheckConstraint(
            "min_selecciones IS NULL OR min_selecciones >= 0",
            name="ck_pregunta_min_selecciones",
        ),
        CheckConstraint(
            "max_selecciones IS NULL OR max_selecciones > 0",
            name="ck_pregunta_max_selecciones",
        ),
        CheckConstraint(
            """
            min_selecciones IS NULL
            OR max_selecciones IS NULL
            OR min_selecciones <= max_selecciones
            """,
            name="ck_pregunta_rango_selecciones",
        ),
        CheckConstraint(
            """
            valor_min IS NULL
            OR valor_max IS NULL
            OR valor_min <= valor_max
            """,
            name="ck_pregunta_rango_valores",
        ),
    )

    respuestas = relationship(
        "Respuesta",
        back_populates="pregunta",
    )


class PreguntaOpcion(Base):
    __tablename__ = "pregunta_opciones"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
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

    valor: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    texto: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    orden: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    es_otro: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    activo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    pregunta = relationship(
        "Pregunta",
        back_populates="opciones",
    )

    __table_args__ = (
        UniqueConstraint(
            "pregunta_id",
            "orden",
            name="uq_pregunta_opcion_orden",
        ),
        UniqueConstraint(
            "pregunta_id",
            "valor",
            name="uq_pregunta_opcion_valor",
        ),
        CheckConstraint(
            "orden > 0",
            name="ck_pregunta_opcion_orden_positivo",
        ),
    )

    respuestas_seleccionadas = relationship(
        "RespuestaOpcion",
        back_populates="opcion",
    )
