# app\schemas\fuente_contexto_proyecto.py

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class FuenteContextoProyectoBase(BaseModel):
    url: str = Field(
        min_length=1,
        max_length=2000,
    )

    titulo: str | None = Field(
        default=None,
        max_length=500,
    )

    tipo: str | None = Field(
        default=None,
        max_length=50,
    )

    publicado_en: datetime | None = None
    metadatos: dict | None = None


class FuenteContextoProyectoCreate(
    FuenteContextoProyectoBase
):
    contexto_id: UUID


class FuenteContextoProyectoRead(
    FuenteContextoProyectoBase
):
    id: UUID
    contexto_id: UUID
    consultado_en: datetime

    model_config = ConfigDict(
        from_attributes=True
    )