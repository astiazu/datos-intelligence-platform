# app\schemas\planificador_contexto.py

from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field


TextoPlan = Annotated[
    str,
    Field(min_length=1),
]


class GenerarPlanContextoRequest(BaseModel):
    contexto_id: UUID


class PlanificadorContextoInput(BaseModel):
    contexto_id: UUID

    objeto_analisis: str = Field(
        min_length=1,
        max_length=300,
    )

    ambito: str | None = Field(
        default=None,
        max_length=300,
    )

    proposito: str | None = None


class PropuestaPlanInvestigacion(BaseModel):
    objetivo: str = Field(
        min_length=1,
    )

    preguntas: list[TextoPlan] = Field(
        default_factory=list,
    )

    ejes: list[TextoPlan] = Field(
        default_factory=list,
    )

    criterios_fuente: list[TextoPlan] = Field(
        default_factory=list,
    )

    exclusiones: list[TextoPlan] = Field(
        default_factory=list,
    )