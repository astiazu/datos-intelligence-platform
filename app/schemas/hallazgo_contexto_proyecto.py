# app\schemas\hallazgo_contexto_proyecto.py

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class HallazgoContextoProyectoBase(BaseModel):
    contenido: str = Field(
        min_length=1,
    )

    categoria: str | None = Field(
        default=None,
        max_length=100,
    )

    incertidumbre: str | None = None


class HallazgoContextoProyectoCreate(
    HallazgoContextoProyectoBase
):
    contexto_id: UUID
    fuente_ids: list[UUID] = Field(
        default_factory=list,
    )


class FuenteHallazgoRead(BaseModel):
    id: UUID
    url: str
    titulo: str | None
    tipo: str | None
    publicado_en: datetime | None

    model_config = ConfigDict(
        from_attributes=True
    )


class HallazgoContextoProyectoRead(
    HallazgoContextoProyectoBase
):
    id: UUID
    contexto_id: UUID
    creado_en: datetime
    fuentes: list[FuenteHallazgoRead] = Field(
        default_factory=list,
    )

    model_config = ConfigDict(
        from_attributes=True
    )