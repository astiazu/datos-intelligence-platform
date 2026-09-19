# app/schemas/actor_fuente.py

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ActorFuenteBase(BaseModel):

    id_externo: str | None = Field(
        default=None,
        max_length=255,
    )

    nombre_visible: str | None = Field(
        default=None,
        max_length=300,
    )

    clave_normalizada: str | None = Field(
        default=None,
        max_length=300,
    )

    metadata_original: dict[str, Any] | None = None

    primera_aparicion: datetime | None = None

    ultima_aparicion: datetime | None = None


class ActorFuenteCreate(ActorFuenteBase):
    fuente_id: UUID


class ActorFuenteUpdate(BaseModel):

    id_externo: str | None = Field(
        default=None,
        max_length=255,
    )

    nombre_visible: str | None = Field(
        default=None,
        max_length=300,
    )

    clave_normalizada: str | None = Field(
        default=None,
        max_length=300,
    )

    metadata_original: dict[str, Any] | None = None

    primera_aparicion: datetime | None = None

    ultima_aparicion: datetime | None = None

    activo: bool | None = None


class ActorFuenteRead(ActorFuenteBase):
    id: UUID
    fuente_id: UUID
    activo: bool
    creado_en: datetime
    actualizado_en: datetime

    model_config = ConfigDict(
        from_attributes=True
    )