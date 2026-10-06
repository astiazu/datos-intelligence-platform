# app\schemas\plan_investigacion_contexto.py

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PlanInvestigacionContextoBase(BaseModel):
    objetivo: str = Field(
        min_length=1,
    )

    preguntas: list[str] = Field(
        default_factory=list,
    )

    ejes: list[str] = Field(
        default_factory=list,
    )

    criterios_fuente: list[str] = Field(
        default_factory=list,
    )

    exclusiones: list[str] = Field(
        default_factory=list,
    )


class PlanInvestigacionContextoCreate(
    PlanInvestigacionContextoBase
):
    contexto_id: UUID


class PlanInvestigacionContextoRead(
    PlanInvestigacionContextoBase
):
    id: UUID
    contexto_id: UUID
    estado: str
    proveedor: str | None = None
    modelo: str | None = None
    creado_en: datetime

    model_config = ConfigDict(
        from_attributes=True
    )