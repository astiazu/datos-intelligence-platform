# app\schemas\planificador_adquisicion_observacion_digital.py

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, Field


TextoAdquisicion = Annotated[
    str,
    Field(min_length=1),
]


class PlanificadorAdquisicionObservacionDigitalInput(BaseModel):
    marco_observacion: str = Field(min_length=1)
    identidades: list[TextoAdquisicion] = Field(min_length=1)


class PropuestaPlanAdquisicionObservacionDigital(BaseModel):
    contextos: list[TextoAdquisicion] = Field(default_factory=list)
    dimensiones: list[TextoAdquisicion] = Field(default_factory=list)