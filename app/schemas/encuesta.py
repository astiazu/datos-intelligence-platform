# app/schemas/encuesta.py
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import EstadoEncuesta


class EncuestaBase(BaseModel):
    nombre: str = Field(min_length=1, max_length=200)
    titulo_publico: str | None = Field(default=None, max_length=300)
    descripcion: str | None = None
    introduccion: str | None = None
    texto_consentimiento: str | None = None
    mensaje_final: str | None = None
    configuracion: dict | None = None


class EncuestaCreate(EncuestaBase):
    investigacion_id: UUID
    estado: EstadoEncuesta = EstadoEncuesta.BORRADOR


class EncuestaUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=200)
    titulo_publico: str | None = Field(default=None, max_length=300)
    descripcion: str | None = None
    introduccion: str | None = None
    texto_consentimiento: str | None = None
    mensaje_final: str | None = None
    configuracion: dict | None = None
    estado: EstadoEncuesta | None = None
    activo: bool | None = None


class EncuestaResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    investigacion_id: UUID
    nombre: str
    version: int
    estado: EstadoEncuesta
    activo: bool
    congelada_en: datetime | None


class EncuestaRead(EncuestaBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    investigacion_id: UUID
    version: int
    estado: EstadoEncuesta
    congelada_en: datetime | None
    activo: bool
    creado_en: datetime
    actualizado_en: datetime


class EncuestaSeccionCreate(BaseModel):
    titulo: str = Field(min_length=1, max_length=250)
    descripcion: str | None = None
    orden: int = Field(gt=0)


class EncuestaSeccionUpdate(BaseModel):
    titulo: str | None = Field(default=None, min_length=1, max_length=250)
    descripcion: str | None = None
    orden: int | None = Field(default=None, gt=0)
    activo: bool | None = None


class EncuestaSeccionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    encuesta_id: UUID
    titulo: str
    descripcion: str | None
    orden: int
    activo: bool
    creado_en: datetime