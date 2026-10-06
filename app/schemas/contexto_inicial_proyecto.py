# app\schemas\contexto_inicial_proyecto.py

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ContextoInicialProyectoBase(BaseModel):
    objeto_analisis: str = Field(
        min_length=2,
        max_length=300,
    )

    ambito: str | None = Field(
        default=None,
        max_length=300,
    )

    proposito: str | None = None
    sintesis: str | None = None
    informe_estructurado: dict | None = None

class ContextoInicialProyectoCreate(
    ContextoInicialProyectoBase
):
    proyecto_id: UUID


class ContextoInicialProyectoUpdate(BaseModel):
    objeto_analisis: str | None = Field(
        default=None,
        min_length=2,
        max_length=300,
    )

    ambito: str | None = Field(
        default=None,
        max_length=300,
    )

    proposito: str | None = None
    sintesis: str | None = None


class ContextoInicialProyectoRead(
    ContextoInicialProyectoBase
):
    id: UUID
    proyecto_id: UUID
    estado: str
    creado_en: datetime
    aprobado_en: datetime | None

    model_config = ConfigDict(
        from_attributes=True
    )