# .\app\schemas\resultado_semantico.py


from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


VersionContrato = Literal["1.0"]


class EvidenciaHallazgo(BaseModel):
    contenido_id: UUID
    relacion: str = "SUSTENTA"
    confianza: float | None = Field(
        default=None,
        ge=0,
        le=1,
    )


class HallazgoSemantico(BaseModel):
    hallazgo_id: str

    etiqueta: str
    descripcion: str | None = None

    frecuencia: int | None = Field(
        default=None,
        ge=0,
    )

    proporcion: float | None = Field(
        default=None,
        ge=0,
        le=1,
    )

    confianza: float | None = Field(
        default=None,
        ge=0,
        le=1,
    )

    metadata: dict[str, Any] | None = None

    evidencias: list[EvidenciaHallazgo] = Field(
        default_factory=list,
    )


class HallazgosUniversales(BaseModel):
    temas: list[HallazgoSemantico] = Field(
        default_factory=list,
    )

    entidades: list[HallazgoSemantico] = Field(
        default_factory=list,
    )

    posturas_expresadas: list[HallazgoSemantico] = Field(
        default_factory=list,
    )

    tonos_sentimientos: list[HallazgoSemantico] = Field(
        default_factory=list,
    )

    intenciones_comunicativas: list[HallazgoSemantico] = Field(
        default_factory=list,
    )

    problemas_necesidades_demandas: list[HallazgoSemantico] = Field(
        default_factory=list,
    )

    patrones_emergentes: list[HallazgoSemantico] = Field(
        default_factory=list,
    )


class DimensionContextual(BaseModel):
    nombre: str
    descripcion: str | None = None

    origen: Literal[
        "MARCO_ANALISIS",
        "CONTEXTO_OBSERVADO",
        "DETECCION_EMERGENTE",
        "REGLA_DETERMINISTICA",
        "MODELO_SEMANTICO",
    ]

    hallazgos: list[HallazgoSemantico] = Field(
        default_factory=list,
    )


class HallazgosContextuales(BaseModel):
    contexto_interpretado: str | None = None

    dimensiones_contextuales: list[DimensionContextual] = Field(
        default_factory=list,
    )

    hallazgos_emergentes: list[HallazgoSemantico] = Field(
        default_factory=list,
    )


class IdentidadAnalisisSemantico(BaseModel):
    ingesta_id: UUID
    contexto_id: UUID

    fecha_captura: datetime

    motor: str
    version_motor: str
    version_contrato: VersionContrato = "1.0"

    contenidos_recibidos: int = Field(
        ge=0,
    )

    contenidos_analizados: int = Field(
        ge=0,
    )

    contenidos_omitidos: int = Field(
        ge=0,
    )

    estado: str

    advertencias: list[str] = Field(
        default_factory=list,
    )

    configuracion: dict[str, Any] | None = None


class ResultadoSemanticoV1(BaseModel):
    identidad_analisis: IdentidadAnalisisSemantico

    hallazgos_universales: HallazgosUniversales = Field(
        default_factory=HallazgosUniversales,
    )

    hallazgos_contextuales: HallazgosContextuales = Field(
        default_factory=HallazgosContextuales,
    )