# app\schemas\cliente.py
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ClienteBase(BaseModel):
    nombre: str = Field(
        min_length=2,
        max_length=200,
    )

    descripcion: str | None = Field(
        default=None,
        max_length=500,
    )


class ClienteCreate(ClienteBase):
    pass


class ClienteUpdate(BaseModel):
    nombre: str | None = Field(
        default=None,
        min_length=2,
        max_length=200,
    )

    descripcion: str | None = Field(
        default=None,
        max_length=500,
    )

    activo: bool | None = None


class ClienteRead(ClienteBase):
    id: UUID
    activo: bool
    creado_en: datetime

    model_config = ConfigDict(
        from_attributes=True
    )