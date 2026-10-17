# app\schemas\identificador_observacion_digital.py

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class IdentificadorObservacionDigitalBase(BaseModel):
    tipo: str = Field(
        min_length=2,
        max_length=50,
    )

    valor: str = Field(
        min_length=1,
        max_length=500,
    )

    plataforma: str | None = Field(
        default=None,
        max_length=50,
    )

    origen: str = Field(
        default="MANUAL",
        min_length=2,
        max_length=50,
    )

    confianza: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
    )

    verificado: bool = False
    activo: bool = True


class IdentificadorObservacionDigitalCreate(
    IdentificadorObservacionDigitalBase
):
    observacion_digital_id: UUID


class IdentificadorObservacionDigitalUpdate(BaseModel):
    tipo: str | None = Field(
        default=None,
        min_length=2,
        max_length=50,
    )

    valor: str | None = Field(
        default=None,
        min_length=1,
        max_length=500,
    )

    plataforma: str | None = Field(
        default=None,
        max_length=50,
    )

    origen: str | None = Field(
        default=None,
        min_length=2,
        max_length=50,
    )

    confianza: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
    )

    verificado: bool | None = None
    activo: bool | None = None


class IdentificadorObservacionDigitalRead(
    IdentificadorObservacionDigitalBase
):
    id: UUID
    observacion_digital_id: UUID
    creado_en: datetime

    model_config = ConfigDict(
        from_attributes=True,
    )