# app\schemas\investigacion.py
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import (
    EstadoInvestigacion,
    MetodologiaInvestigacion,
    TipoInvestigacion,
    TipoMuestreo,
)


class InvestigacionCreate(BaseModel):
    proyecto_id: UUID

    nombre: str = Field(min_length=1, max_length=200)
    descripcion: str | None = None
    codigo: str | None = Field(default=None, max_length=50)

    tipo: TipoInvestigacion = TipoInvestigacion.OPINION_PUBLICA
    metodologia: MetodologiaInvestigacion = MetodologiaInvestigacion.CUANTITATIVA
    estado: EstadoInvestigacion = EstadoInvestigacion.BORRADOR

    objetivo_general: str | None = None
    objetivos_especificos: list[Any] | None = None
    preguntas_investigacion: list[Any] | None = None
    hipotesis: str | None = None
    variables_clave: list[Any] | None = None

    universo_descripcion: str | None = None
    universo_estimado: int | None = Field(default=None, gt=0)
    unidad_analisis: str | None = Field(default=None, max_length=150)
    criterios_inclusion: list[Any] | None = None
    criterios_exclusion: list[Any] | None = None
    fuente_universo: str | None = Field(default=None, max_length=255)
    marco_muestral_descripcion: str | None = None

    alcance_territorial: dict[str, Any] | list[Any] | None = None

    variables_segmentacion: list[Any] | None = None
    cuotas_objetivo: dict[str, Any] | list[Any] | None = None

    usar_precision_muestral: bool = True
    tipo_muestreo: TipoMuestreo | None = None
    tamano_muestra_objetivo: int | None = Field(default=None, gt=0)

    margen_error_objetivo: Decimal | None = Field(
        default=None,
        gt=0,
        le=100,
    )

    nivel_confianza: Decimal | None = Field(
        default=None,
        gt=0,
        le=100,
    )

    supuesto_p: Decimal | None = Field(
        default=None,
        gt=0,
        lt=1,
    )

    estratos: list[Any] | None = None

    ponderacion_prevista: bool = False
    variables_ponderacion: list[Any] | None = None

    fuente_contactos: dict[str, Any] | list[Any] | None = None
    cobertura_variables: dict[str, Any] | None = None

    fecha_inicio_prevista: date | None = None
    fecha_fin_prevista: date | None = None

    notas_metodologicas: str | None = None
    advertencias_metodologicas: list[Any] | None = None

    @model_validator(mode="after")
    def validar_fechas(self):
        if (
            self.fecha_inicio_prevista is not None
            and self.fecha_fin_prevista is not None
            and self.fecha_fin_prevista < self.fecha_inicio_prevista
        ):
            raise ValueError(
                "La fecha de fin prevista no puede ser anterior "
                "a la fecha de inicio prevista"
            )

        return self


class InvestigacionUpdate(BaseModel):
    proyecto_id: UUID | None = None

    nombre: str | None = Field(default=None, min_length=1, max_length=200)
    descripcion: str | None = None
    codigo: str | None = Field(default=None, max_length=50)

    tipo: TipoInvestigacion | None = None
    metodologia: MetodologiaInvestigacion | None = None
    estado: EstadoInvestigacion | None = None

    objetivo_general: str | None = None
    objetivos_especificos: list[Any] | None = None
    preguntas_investigacion: list[Any] | None = None
    hipotesis: str | None = None
    variables_clave: list[Any] | None = None

    universo_descripcion: str | None = None
    universo_estimado: int | None = Field(default=None, gt=0)
    unidad_analisis: str | None = Field(default=None, max_length=150)
    criterios_inclusion: list[Any] | None = None
    criterios_exclusion: list[Any] | None = None
    fuente_universo: str | None = Field(default=None, max_length=255)
    marco_muestral_descripcion: str | None = None

    alcance_territorial: dict[str, Any] | list[Any] | None = None

    variables_segmentacion: list[Any] | None = None
    cuotas_objetivo: dict[str, Any] | list[Any] | None = None

    usar_precision_muestral: bool | None = None
    tipo_muestreo: TipoMuestreo | None = None
    tamano_muestra_objetivo: int | None = Field(default=None, gt=0)

    margen_error_objetivo: Decimal | None = Field(
        default=None,
        gt=0,
        le=100,
    )

    nivel_confianza: Decimal | None = Field(
        default=None,
        gt=0,
        le=100,
    )

    supuesto_p: Decimal | None = Field(
        default=None,
        gt=0,
        lt=1,
    )

    estratos: list[Any] | None = None

    ponderacion_prevista: bool | None = None
    variables_ponderacion: list[Any] | None = None

    fuente_contactos: dict[str, Any] | list[Any] | None = None
    cobertura_variables: dict[str, Any] | None = None

    fecha_inicio_prevista: date | None = None
    fecha_fin_prevista: date | None = None

    fecha_inicio_real: datetime | None = None
    fecha_fin_real: datetime | None = None

    notas_metodologicas: str | None = None
    advertencias_metodologicas: list[Any] | None = None

    activo: bool | None = None


class InvestigacionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    proyecto_id: UUID

    nombre: str
    descripcion: str | None
    codigo: str | None

    tipo: TipoInvestigacion
    metodologia: MetodologiaInvestigacion
    estado: EstadoInvestigacion

    objetivo_general: str | None
    objetivos_especificos: list[Any] | None
    preguntas_investigacion: list[Any] | None
    hipotesis: str | None
    variables_clave: list[Any] | None

    universo_descripcion: str | None
    universo_estimado: int | None
    unidad_analisis: str | None
    criterios_inclusion: list[Any] | None
    criterios_exclusion: list[Any] | None
    fuente_universo: str | None
    marco_muestral_descripcion: str | None

    alcance_territorial: dict[str, Any] | list[Any] | None

    variables_segmentacion: list[Any] | None
    cuotas_objetivo: dict[str, Any] | list[Any] | None

    usar_precision_muestral: bool
    tipo_muestreo: TipoMuestreo | None
    tamano_muestra_objetivo: int | None
    margen_error_objetivo: Decimal | None
    nivel_confianza: Decimal | None
    supuesto_p: Decimal | None

    estratos: list[Any] | None

    ponderacion_prevista: bool
    variables_ponderacion: list[Any] | None

    fuente_contactos: dict[str, Any] | list[Any] | None
    cobertura_variables: dict[str, Any] | None

    fecha_inicio_prevista: date | None
    fecha_fin_prevista: date | None

    fecha_inicio_real: datetime | None
    fecha_fin_real: datetime | None

    version_diseno: int

    notas_metodologicas: str | None
    advertencias_metodologicas: list[Any] | None

    activo: bool
    creado_en: datetime
    actualizado_en: datetime


class InvestigacionResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    proyecto_id: UUID

    nombre: str
    codigo: str | None

    tipo: TipoInvestigacion
    metodologia: MetodologiaInvestigacion
    estado: EstadoInvestigacion

    universo_estimado: int | None
    tamano_muestra_objetivo: int | None

    fecha_inicio_prevista: date | None
    fecha_fin_prevista: date | None

    version_diseno: int
    activo: bool

    creado_en: datetime