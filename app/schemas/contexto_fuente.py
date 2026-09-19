# app/schemas/contexto_fuente.py

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import TipoContextoFuente


class ContextoFuenteBase(BaseModel):

    tipo: TipoContextoFuente

    titulo: str | None = Field(
        default=None,
        max_length=300,
    )

    descripcion: str | None = None

    contenido_original: str | None = None

    url_origen: str | None = None

    id_externo: str | None = Field(
        default=None,
        max_length=255,
    )

    fecha_origen: datetime | None = None

    metadata_original: dict[str, Any] | None = None


class ContextoFuenteCreate(ContextoFuenteBase):
    fuente_id: UUID


class ContextoFuenteUpdate(BaseModel):

    tipo: TipoContextoFuente | None = None

    titulo: str | None = Field(
        default=None,
        max_length=300,
    )

    descripcion: str | None = None

    contenido_original: str | None = None

    url_origen: str | None = None

    id_externo: str | None = Field(
        default=None,
        max_length=255,
    )

    fecha_origen: datetime | None = None

    metadata_original: dict[str, Any] | None = None

    activo: bool | None = None


class ContextoFuenteRead(ContextoFuenteBase):
    id: UUID
    fuente_id: UUID
    activo: bool
    creado_en: datetime
    actualizado_en: datetime

    model_config = ConfigDict(
        from_attributes=True
    )