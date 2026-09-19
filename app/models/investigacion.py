# app/models/investigacion.py
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import (
    EstadoInvestigacion,
    MetodologiaInvestigacion,
    TipoInvestigacion,
    TipoMuestreo,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Investigacion(Base):
    __tablename__ = "investigaciones"

    __table_args__ = (
        UniqueConstraint(
            "proyecto_id",
            "nombre",
            name="uq_investigaciones_proyecto_nombre",
        ),
        CheckConstraint(
            "tamano_muestra_objetivo IS NULL OR tamano_muestra_objetivo > 0",
            name="ck_investigacion_muestra_positiva",
        ),
        CheckConstraint(
            "universo_estimado IS NULL OR universo_estimado > 0",
            name="ck_investigacion_universo_positivo",
        ),
        CheckConstraint(
            "margen_error_objetivo IS NULL "
            "OR (margen_error_objetivo > 0 AND margen_error_objetivo <= 100)",
            name="ck_investigacion_margen_error",
        ),
        CheckConstraint(
            "nivel_confianza IS NULL "
            "OR (nivel_confianza > 0 AND nivel_confianza <= 100)",
            name="ck_investigacion_nivel_confianza",
        ),
        CheckConstraint(
            "supuesto_p IS NULL "
            "OR (supuesto_p > 0 AND supuesto_p < 1)",
            name="ck_investigacion_supuesto_p",
        ),
    )

    # =========================================================
    # IDENTIDAD
    # =========================================================

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    proyecto_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(
            "proyectos.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    nombre: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
    )

    descripcion: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    codigo: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        index=True,
    )

    # =========================================================
    # CLASIFICACIÓN
    # =========================================================

    tipo: Mapped[TipoInvestigacion] = mapped_column(
        Enum(
            TipoInvestigacion,
            name="tipo_investigacion",
            native_enum=False,
        ),
        nullable=False,
        default=TipoInvestigacion.OPINION_PUBLICA,
        index=True,
    )

    metodologia: Mapped[MetodologiaInvestigacion] = mapped_column(
        Enum(
            MetodologiaInvestigacion,
            name="metodologia_investigacion",
            native_enum=False,
        ),
        nullable=False,
        default=MetodologiaInvestigacion.CUANTITATIVA,
    )

    estado: Mapped[EstadoInvestigacion] = mapped_column(
        Enum(
            EstadoInvestigacion,
            name="estado_investigacion",
            native_enum=False,
        ),
        nullable=False,
        default=EstadoInvestigacion.BORRADOR,
        index=True,
    )

    # =========================================================
    # OBJETIVOS DE INVESTIGACIÓN
    # =========================================================

    objetivo_general: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    objetivos_especificos: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    preguntas_investigacion: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    hipotesis: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    variables_clave: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # =========================================================
    # UNIVERSO OBJETIVO
    # =========================================================

    universo_descripcion: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    universo_estimado: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    unidad_analisis: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    criterios_inclusion: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    criterios_exclusion: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    fuente_universo: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    marco_muestral_descripcion: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # =========================================================
    # TERRITORIO
    # =========================================================

    alcance_territorial: Mapped[dict | list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # Ejemplo futuro:
    #
    # {
    #   "pais": "Argentina",
    #   "provincia": "Córdoba",
    #   "departamentos": ["San Alberto", "San Javier"],
    #   "localidades": ["Mina Clavero", "Villa Dolores"]
    # }

    # =========================================================
    # SEGMENTACIÓN
    # =========================================================

    variables_segmentacion: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    cuotas_objetivo: Mapped[dict | list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # Ejemplo:
    #
    # [
    #   {
    #       "variable": "sexo",
    #       "categoria": "Masculino",
    #       "porcentaje": 48
    #   },
    #   {
    #       "variable": "sexo",
    #       "categoria": "Femenino",
    #       "porcentaje": 52
    #   }
    # ]

    # =========================================================
    # DISEÑO MUESTRAL
    # =========================================================
    usar_precision_muestral: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )

    tipo_muestreo: Mapped[TipoMuestreo | None] = mapped_column(
        Enum(
            TipoMuestreo,
            name="tipo_muestreo",
            native_enum=False,
        ),
        nullable=True,
    )

    tamano_muestra_objetivo: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    margen_error_objetivo: Mapped[Decimal | None] = mapped_column(
        Numeric(
            precision=5,
            scale=2,
        ),
        nullable=True,
    )

    nivel_confianza: Mapped[Decimal | None] = mapped_column(
        Numeric(
            precision=5,
            scale=2,
        ),
        nullable=True,
    )

    supuesto_p: Mapped[Decimal | None] = mapped_column(
        Numeric(
            precision=4,
            scale=3,
        ),
        nullable=True,
    )

    estratos: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    ponderacion_prevista: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    variables_ponderacion: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # =========================================================
    # DISPONIBILIDAD / COBERTURA
    # =========================================================

    fuente_contactos: Mapped[dict | list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # Ejemplo:
    #
    # {
    #   "base_cliente": true,
    #   "panel_datosconsultora": true
    # }

    cobertura_variables: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # Ejemplo:
    #
    # {
    #   "localidad": 98.5,
    #   "edad": 82.4,
    #   "sexo": 77.1,
    #   "educacion": 51.2
    # }

    # =========================================================
    # TRABAJO DE CAMPO
    # =========================================================

    fecha_inicio_prevista: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    fecha_fin_prevista: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    fecha_inicio_real: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    fecha_fin_real: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # =========================================================
    # CONTROL METODOLÓGICO
    # =========================================================

    version_diseno: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )

    notas_metodologicas: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    advertencias_metodologicas: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # =========================================================
    # SISTEMA
    # =========================================================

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

    # =========================================================
    # RELACIONES
    # =========================================================

    proyecto = relationship(
        "Proyecto",
        back_populates="investigaciones",
    )

    universos = relationship(
    "UniversoSnapshot",
    back_populates="investigacion",
    )

    muestras = relationship(
        "Muestra",
        back_populates="investigacion",
    )

    encuestas = relationship(
    "Encuesta",
    back_populates="investigacion",
    )

    campanas = relationship(
    "Campana",
    back_populates="investigacion",
    )

    contextos_fuente = relationship(
        "InvestigacionContexto",
        back_populates="investigacion",
    )