# app/schemas/ingesta.py

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import (
    MetodoIngesta,
    EstadoIngesta,
    EstadoExtraccionArchivo,
    CompletitudFuente,
)


class IngestaBase(BaseModel):

    metodo: MetodoIngesta

    fecha_captura: datetime

    archivo_nombre: str | None = Field(
        default=None,
        max_length=500,
    )

    archivo_hash: str | None = Field(
        default=None,
        max_length=128,
    )

    archivo_referencia: str | None = None

    parser: str | None = Field(
        default=None,
        max_length=100,
    )

    parser_version: str | None = Field(
        default=None,
        max_length=50,
    )

    estado: EstadoIngesta = EstadoIngesta.PENDIENTE

    extraccion_archivo: EstadoExtraccionArchivo = (
        EstadoExtraccionArchivo.NO_APLICA
    )

    completitud_fuente: CompletitudFuente = (
        CompletitudFuente.NO_VERIFICADA
    )

    cantidad_registros: int = Field(
        default=0,
        ge=0,
    )

    metadata_ingesta: dict[str, Any] | None = None


class IngestaCreate(IngestaBase):
    contexto_id: UUID


class IngestaUpdate(BaseModel):

    estado: EstadoIngesta | None = None

    extraccion_archivo: EstadoExtraccionArchivo | None = None

    completitud_fuente: CompletitudFuente | None = None

    cantidad_registros: int | None = Field(
        default=None,
        ge=0,
    )

    archivo_referencia: str | None = None

    parser: str | None = Field(
        default=None,
        max_length=100,
    )

    parser_version: str | None = Field(
        default=None,
        max_length=50,
    )

    metadata_ingesta: dict[str, Any] | None = None


class IngestaRead(IngestaBase):
    id: UUID
    contexto_id: UUID
    creado_en: datetime

    model_config = ConfigDict(
        from_attributes=True
    )