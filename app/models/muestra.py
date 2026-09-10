# Datos_Intelligence_v2\app\models\muestra.py
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    CheckConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import (
    EstadoMuestra,
    MetodoSeleccionMuestra,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Muestra(Base):
    __tablename__ = "muestras"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    investigacion_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "investigaciones.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    universo_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "universos_snapshot.id",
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

    estado: Mapped[EstadoMuestra] = mapped_column(
        SAEnum(
            EstadoMuestra,
            native_enum=False,
            name="estado_muestra",
        ),
        nullable=False,
        default=EstadoMuestra.BORRADOR,
        index=True,
    )

    metodo_seleccion: Mapped[MetodoSeleccionMuestra] = mapped_column(
        SAEnum(
            MetodoSeleccionMuestra,
            native_enum=False,
            name="metodo_seleccion_muestra",
        ),
        nullable=False,
    )

    tamano_objetivo: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    tamano_seleccionado: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    parametros_seleccion: Mapped[dict | list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    cuotas_aplicadas: Mapped[dict | list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    semilla_aleatoria: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    margen_error_teorico: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True,
    )

    nivel_confianza: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True,
    )

    observaciones: Mapped[str | None] = mapped_column(
        Text,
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

    investigacion = relationship(
        "Investigacion",
        back_populates="muestras",
    )

    universo = relationship(
        "UniversoSnapshot",
    )

    miembros = relationship(
        "MuestraMiembro",
        back_populates="muestra",
    )

    __table_args__ = (
        UniqueConstraint(
            "investigacion_id",
            "version",
            name="uq_muestra_investigacion_version",
        ),
        CheckConstraint(
            "version > 0",
            name="ck_muestra_version_positiva",
        ),
        CheckConstraint(
            "tamano_objetivo > 0",
            name="ck_muestra_tamano_objetivo_positivo",
        ),
        CheckConstraint(
            "tamano_seleccionado >= 0",
            name="ck_muestra_tamano_seleccionado_no_negativo",
        ),
        CheckConstraint(
            "margen_error_teorico IS NULL OR "
            "(margen_error_teorico > 0 AND margen_error_teorico <= 100)",
            name="ck_muestra_margen_error_rango",
        ),
        CheckConstraint(
            "nivel_confianza IS NULL OR "
            "(nivel_confianza > 0 AND nivel_confianza <= 100)",
            name="ck_muestra_nivel_confianza_rango",
        ),
    )
    campanas = relationship(
    "Campana",
    back_populates="muestra",
    )

class MuestraMiembro(Base):
    __tablename__ = "muestra_miembros"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    muestra_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "muestras.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    contacto_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "contactos.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    estrato: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    cuota: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    orden_seleccion: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    probabilidad_seleccion: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 10),
        nullable=True,
    )

    peso_diseno: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 6),
        nullable=True,
    )

    atributos_snapshot: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    muestra = relationship(
        "Muestra",
        back_populates="miembros",
    )

    contacto = relationship(
        "Contacto",
    )

    __table_args__ = (
        UniqueConstraint(
            "muestra_id",
            "contacto_id",
            name="uq_muestra_miembro_contacto",
        ),
        CheckConstraint(
            "orden_seleccion IS NULL OR orden_seleccion > 0",
            name="ck_muestra_miembro_orden_positivo",
        ),
        CheckConstraint(
            "probabilidad_seleccion IS NULL OR "
            "(probabilidad_seleccion > 0 AND probabilidad_seleccion <= 1)",
            name="ck_muestra_miembro_probabilidad_rango",
        ),
        CheckConstraint(
            "peso_diseno IS NULL OR peso_diseno > 0",
            name="ck_muestra_miembro_peso_positivo",
        ),
    )

    participaciones = relationship(
        "Participacion",
        back_populates="muestra_miembro",
    )