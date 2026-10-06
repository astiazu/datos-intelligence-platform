# app\schemas\proyecto.py
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProyectoBase(BaseModel):
    nombre: str = Field(
        min_length=2,
        max_length=200,
    )

    descripcion: str | None = Field(
        default=None,
        max_length=500,
    )

    marco_analisis: str | None = Field(
        default=None,
    )

class ProyectoCreate(ProyectoBase):
    cliente_id: UUID

class ProyectoUpdate(BaseModel):
    nombre: str | None = Field(
        default=None,
        min_length=2,
        max_length=200,
    )

    descripcion: str | None = Field(
        default=None,
        max_length=500,
    )

    marco_analisis: str | None = Field(
        default=None,
    )

class ProyectoRead(ProyectoBase):
    id: UUID
    cliente_id: UUID
    creado_en: datetime

    model_config = ConfigDict(
        from_attributes=True
    )