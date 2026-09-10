# app/schemas/muestra.py
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import (
    EstadoMuestra,
    MetodoSeleccionMuestra,
)


class MuestraBase(BaseModel):
    nombre: str = Field(
        min_length=1,
        max_length=200,
    )

    metodo_seleccion: MetodoSeleccionMuestra

    tamano_objetivo: int = Field(gt=0)

    parametros_seleccion: dict | list | None = None
    cuotas_aplicadas: dict | list | None = None

    semilla_aleatoria: str | None = Field(
        default=None,
        max_length=100,
    )

    margen_error_teorico: Decimal | None = Field(
        default=None,
        gt=0,
        le=100,
    )

    nivel_confianza: Decimal | None = Field(
        default=None,
        gt=0,
        le=100,
    )

    observaciones: str | None = None


class MuestraCreate(MuestraBase):
    investigacion_id: UUID
    universo_id: UUID

    estado: EstadoMuestra = EstadoMuestra.BORRADOR


class MuestraUpdate(BaseModel):
    nombre: str | None = Field(
        default=None,
        min_length=1,
        max_length=200,
    )

    estado: EstadoMuestra | None = None

    metodo_seleccion: MetodoSeleccionMuestra | None = None

    tamano_objetivo: int | None = Field(
        default=None,
        gt=0,
    )

    parametros_seleccion: dict | list | None = None
    cuotas_aplicadas: dict | list | None = None

    semilla_aleatoria: str | None = Field(
        default=None,
        max_length=100,
    )

    margen_error_teorico: Decimal | None = Field(
        default=None,
        gt=0,
        le=100,
    )

    nivel_confianza: Decimal | None = Field(
        default=None,
        gt=0,
        le=100,
    )

    observaciones: str | None = None

    activo: bool | None = None


class MuestraResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    investigacion_id: UUID
    universo_id: UUID

    nombre: str
    version: int
    estado: EstadoMuestra

    metodo_seleccion: MetodoSeleccionMuestra

    tamano_objetivo: int
    tamano_seleccionado: int

    activo: bool


class MuestraRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    investigacion_id: UUID
    universo_id: UUID

    nombre: str
    version: int
    estado: EstadoMuestra

    metodo_seleccion: MetodoSeleccionMuestra

    tamano_objetivo: int
    tamano_seleccionado: int

    parametros_seleccion: dict | list | None
    cuotas_aplicadas: dict | list | None

    semilla_aleatoria: str | None

    margen_error_teorico: Decimal | None
    nivel_confianza: Decimal | None

    observaciones: str | None

    congelada_en: datetime | None

    activo: bool
    creado_en: datetime


class MuestraMiembroRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    muestra_id: UUID
    contacto_id: UUID

    estrato: str | None
    cuota: str | None

    orden_seleccion: int | None

    probabilidad_seleccion: Decimal | None
    peso_diseno: Decimal | None

    atributos_snapshot: dict | None

    creado_en: datetime