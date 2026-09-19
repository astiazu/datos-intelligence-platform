# app/schemas/contenido.py

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import (
    TipoContenidoFuente,
    ConfianzaExtraccion,
)


class ContenidoBase(BaseModel):

    id_externo: str | None = Field(
        default=None,
        max_length=255,
    )

    tipo: TipoContenidoFuente

    autor_visible_original: str | None = Field(
        default=None,
        max_length=300,
    )

    responde_a_visible: str | None = Field(
        default=None,
        max_length=300,
    )

    texto_original: str | None = None

    fecha_origen: datetime | None = None

    fecha_visible_original: str | None = Field(
        default=None,
        max_length=100,
    )

    interacciones: dict[str, Any] | None = None

    editado: bool = False

    truncado: bool = False

    confianza_extraccion: ConfianzaExtraccion = (
        ConfianzaExtraccion.NO_DETERMINADA
    )

    metadata_original: dict[str, Any] | None = None


class ContenidoCreate(ContenidoBase):

    ingesta_id: UUID
    contexto_id: UUID

    actor_fuente_id: UUID | None = None

    contenido_padre_id: UUID | None = None


class ContenidoUpdate(BaseModel):

    actor_fuente_id: UUID | None = None

    contenido_padre_id: UUID | None = None

    texto_original: str | None = None

    fecha_origen: datetime | None = None

    interacciones: dict[str, Any] | None = None

    editado: bool | None = None

    truncado: bool | None = None

    confianza_extraccion: ConfianzaExtraccion | None = None

    metadata_original: dict[str, Any] | None = None


class ContenidoRead(ContenidoBase):

    id: UUID

    ingesta_id: UUID
    contexto_id: UUID

    actor_fuente_id: UUID | None
    contenido_padre_id: UUID | None

    creado_en: datetime

    model_config = ConfigDict(
        from_attributes=True
    )