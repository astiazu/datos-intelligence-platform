# app/schemas/escucha.py

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EscuchaCreate(BaseModel):
    cliente_id: UUID
    proyecto_id: UUID | None = None
    nombre: str = Field(min_length=1, max_length=200)
    descripcion: str | None = None
    marco_analisis: str | None = None


class EscuchaUpdate(BaseModel):
    proyecto_id: UUID | None = None
    nombre: str | None = Field(
        default=None,
        min_length=1,
        max_length=200,
    )
    descripcion: str | None = None
    marco_analisis: str | None = None
    activo: bool | None = None


class EscuchaRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    cliente_id: UUID
    proyecto_id: UUID | None

    nombre: str
    descripcion: str | None
    marco_analisis: str | None
    activo: bool

    creado_en: datetime
    actualizado_en: datetime


class EscuchaResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    cliente_id: UUID
    proyecto_id: UUID | None

    nombre: str
    descripcion: str | None
    marco_analisis: str | None
    activo: bool

    creado_en: datetime