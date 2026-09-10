from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import EstadoUniverso


class UniversoBase(BaseModel):
    nombre: str = Field(
        min_length=1,
        max_length=200,
    )

    criterios_aplicados: dict | list | None = None
    fuentes_utilizadas: dict | list | None = None

    cobertura_variables: dict | None = None
    advertencias: list | None = None
    observaciones: str | None = None


class UniversoCreate(UniversoBase):
    investigacion_id: UUID

    estado: EstadoUniverso = EstadoUniverso.BORRADOR


class UniversoUpdate(BaseModel):
    nombre: str | None = Field(
        default=None,
        min_length=1,
        max_length=200,
    )

    estado: EstadoUniverso | None = None

    criterios_aplicados: dict | list | None = None
    fuentes_utilizadas: dict | list | None = None

    cobertura_variables: dict | None = None
    advertencias: list | None = None
    observaciones: str | None = None

    activo: bool | None = None


class UniversoResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    investigacion_id: UUID

    nombre: str
    version: int
    estado: EstadoUniverso

    total_evaluados: int
    total_elegibles: int
    total_excluidos: int

    activo: bool


class UniversoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    investigacion_id: UUID

    nombre: str
    version: int
    estado: EstadoUniverso

    criterios_aplicados: dict | list | None
    fuentes_utilizadas: dict | list | None

    total_evaluados: int
    total_elegibles: int
    total_excluidos: int

    cobertura_variables: dict | None
    advertencias: list | None
    observaciones: str | None

    congelado_en: datetime | None

    activo: bool
    creado_en: datetime


class UniversoMiembroRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    universo_id: UUID
    contacto_id: UUID

    elegible: bool
    motivo_exclusion: str | None

    atributos_snapshot: dict | None

    creado_en: datetime