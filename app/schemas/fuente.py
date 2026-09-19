# app/schemas/fuente.py

from datetime import datetime
from uuid import UUID
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import TipoFuente, CanalFuente


class FuenteBase(BaseModel):
    nombre: str = Field(
        min_length=2,
        max_length=200,
    )

    descripcion: str | None = None

    tipo: TipoFuente

    canal: CanalFuente

    configuracion: dict[str, Any] | None = None


class FuenteCreate(FuenteBase):
    cliente_id: UUID


class FuenteUpdate(BaseModel):
    nombre: str | None = Field(
        default=None,
        min_length=2,
        max_length=200,
    )

    descripcion: str | None = None

    tipo: TipoFuente | None = None

    canal: CanalFuente | None = None

    configuracion: dict[str, Any] | None = None

    activo: bool | None = None


class FuenteRead(FuenteBase):
    id: UUID
    cliente_id: UUID
    activo: bool
    creado_en: datetime
    actualizado_en: datetime

    model_config = ConfigDict(
        from_attributes=True
    )