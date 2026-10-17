# app\schemas\clasificacion_contextual_digital.py
"""Contrato V1 de clasificación contextual de evidencias digitales.

Este esquema no realiza inferencias, persistencia ni cálculos agregados.
"""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


PertinenciaDigital = Literal["PERTINENTE", "NO_PERTINENTE", "INCIERTA"]
NaturalezaDigital = Literal[
    "PERIODISTICA",
    "OPINION",
    "DECLARACION",
    "INSTITUCIONAL",
    "PUBLICACION_PERSONAL",
    "OTRA",
    "NO_DETERMINABLE",
]
PolaridadDigital = Literal[
    "POSITIVA", "NEGATIVA", "NEUTRA", "MIXTA", "NO_DETERMINABLE"
]
EstadoClasificacionDigital = Literal[
    "CLASIFICADA", "INSUFICIENTE", "NO_PERTINENTE", "FALLIDA"
]
TipoEmisorDigital = Literal[
    "AUTOR", "FUENTE_CITADA", "COMENTARISTA", "INSTITUCION", "NO_DETERMINABLE"
]


class FragmentoRespaldoDigital(BaseModel):
    model_config = ConfigDict(extra="forbid")

    texto: str = Field(min_length=1, max_length=1500)


class ValoracionContextualDigital(BaseModel):
    model_config = ConfigDict(extra="forbid")

    objeto: str = Field(min_length=1, max_length=500)
    dirigida_a_identidad: bool
    polaridad: PolaridadDigital
    tipo_emisor: TipoEmisorDigital
    emisor: str | None = Field(default=None, max_length=500)
    confianza: float | None = Field(default=None, ge=0, le=1)
    respaldos: list[FragmentoRespaldoDigital] = Field(min_length=1)


class ClasificacionContextualDigitalV1(BaseModel):
    """Resultado individual de una evidencia en una ejecución congelada."""

    model_config = ConfigDict(extra="forbid")

    version_contrato: Literal["1.0"] = "1.0"
    ejecucion_id: UUID
    evidencia_id: UUID
    estado: EstadoClasificacionDigital
    pertinencia: PertinenciaDigital
    naturaleza: NaturalezaDigital
    valoraciones: list[ValoracionContextualDigital] = Field(default_factory=list)
    temas: list[str] = Field(default_factory=list)
    advertencias: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validar_coherencia(self) -> "ClasificacionContextualDigitalV1":
        if self.estado == "NO_PERTINENTE" and self.pertinencia != "NO_PERTINENTE":
            raise ValueError("NO_PERTINENTE exige pertinencia NO_PERTINENTE.")
        if self.pertinencia == "NO_PERTINENTE" and self.estado != "NO_PERTINENTE":
            raise ValueError("Una evidencia no pertinente requiere estado NO_PERTINENTE.")
        if self.estado in {"NO_PERTINENTE", "INSUFICIENTE", "FALLIDA"} and self.valoraciones:
            raise ValueError("Un resultado no clasificado no puede contener valoraciones.")
        if self.estado == "CLASIFICADA" and self.pertinencia != "PERTINENTE":
            raise ValueError("CLASIFICADA exige pertinencia PERTINENTE.")
        return self
