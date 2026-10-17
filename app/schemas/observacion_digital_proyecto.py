# app\schemas\observacion_digital_proyecto.py

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ObservacionDigitalProyectoBase(BaseModel):
    nombre: str = Field(
        min_length=2,
        max_length=200,
    )

    descripcion: str | None = None

    marco_observacion: str = Field(
        min_length=2,
    )


class ObservacionDigitalProyectoCreate(
    ObservacionDigitalProyectoBase
):
    proyecto_id: UUID


class ObservacionDigitalProyectoUpdate(BaseModel):
    nombre: str | None = Field(
        default=None,
        min_length=2,
        max_length=200,
    )

    descripcion: str | None = None

    marco_observacion: str | None = Field(
        default=None,
        min_length=2,
    )


class ObservacionDigitalProyectoRead(
    ObservacionDigitalProyectoBase
):
    id: UUID
    proyecto_id: UUID
    estado: str
    creado_en: datetime
    actualizado_en: datetime | None

    model_config = ConfigDict(
        from_attributes=True,
    )