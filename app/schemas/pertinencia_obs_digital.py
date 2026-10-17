# app\schemas\pertinencia_obs_digital.py

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


TipoAparicionDigital = Literal[
    "PUBLICACION_PROPIA",
    "MENCION_TEXTUAL",
    "ETIQUETA",
    "REFERENCIA_CONTEXTUAL_VERIFICADA",
    "OTRA",
]


class PertinenciaObsDigitalInput(BaseModel):
    marco_observacion: str = Field(min_length=1)
    identidades: list[str] = Field(min_length=1)
    url: str = Field(min_length=1)
    titulo: str | None = None
    contenido: str = Field(min_length=1)


class ResultadoPertinenciaObsDigital(BaseModel):
    pertinente: bool
    identidad_encontrada: str | None = None
    tipo_aparicion: TipoAparicionDigital | None = None
    fundamento: str = Field(min_length=1)

    estado_identidad: Literal[
        "SUSTENTADA",
        "AMBIGUA",
        "HOMONIMO",
        "NO_ESTABLECIDA",
    ] = "NO_ESTABLECIDA"

    relacion_marco: Literal[
        "SUSTENTADA",
        "INSUFICIENTE",
    ] = "INSUFICIENTE"

    suficiencia_documental: Literal[
        "SUFICIENTE",
        "INSUFICIENTE",
    ] = "INSUFICIENTE"