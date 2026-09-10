# app/schemas/pregunta.py
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import TipoPregunta


class PreguntaCreate(BaseModel):
    seccion_id: UUID | None = None
    codigo: str | None = Field(default=None, max_length=50)
    texto: str = Field(min_length=1)
    tipo: TipoPregunta
    orden: int = Field(gt=0)
    obligatoria: bool = False
    ayuda: str | None = None
    aleatorizar_opciones: bool = False
    min_selecciones: int | None = Field(default=None, ge=0)
    max_selecciones: int | None = Field(default=None, gt=0)
    valor_min: int | None = None
    valor_max: int | None = None
    configuracion: dict | None = None

    @model_validator(mode="after")
    def validar_rangos(self):
        if (
            self.min_selecciones is not None
            and self.max_selecciones is not None
            and self.min_selecciones > self.max_selecciones
        ):
            raise ValueError(
                "min_selecciones no puede ser mayor que max_selecciones."
            )

        if (
            self.valor_min is not None
            and self.valor_max is not None
            and self.valor_min > self.valor_max
        ):
            raise ValueError(
                "valor_min no puede ser mayor que valor_max."
            )

        return self


class PreguntaUpdate(BaseModel):
    seccion_id: UUID | None = None
    codigo: str | None = Field(default=None, max_length=50)
    texto: str | None = Field(default=None, min_length=1)
    tipo: TipoPregunta | None = None
    orden: int | None = Field(default=None, gt=0)
    obligatoria: bool | None = None
    ayuda: str | None = None
    aleatorizar_opciones: bool | None = None
    min_selecciones: int | None = Field(default=None, ge=0)
    max_selecciones: int | None = Field(default=None, gt=0)
    valor_min: int | None = None
    valor_max: int | None = None
    configuracion: dict | None = None
    activo: bool | None = None

    @model_validator(mode="after")
    def validar_rangos(self):
        if (
            self.min_selecciones is not None
            and self.max_selecciones is not None
            and self.min_selecciones > self.max_selecciones
        ):
            raise ValueError(
                "min_selecciones no puede ser mayor que max_selecciones."
            )

        if (
            self.valor_min is not None
            and self.valor_max is not None
            and self.valor_min > self.valor_max
        ):
            raise ValueError(
                "valor_min no puede ser mayor que valor_max."
            )

        return self


class PreguntaRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    encuesta_id: UUID
    seccion_id: UUID | None
    codigo: str | None
    texto: str
    tipo: TipoPregunta
    orden: int
    obligatoria: bool
    ayuda: str | None
    aleatorizar_opciones: bool
    min_selecciones: int | None
    max_selecciones: int | None
    valor_min: int | None
    valor_max: int | None
    configuracion: dict | None
    activo: bool
    creado_en: datetime


class PreguntaOpcionCreate(BaseModel):
    valor: str = Field(min_length=1, max_length=100)
    texto: str = Field(min_length=1, max_length=500)
    orden: int = Field(gt=0)
    es_otro: bool = False


class PreguntaOpcionUpdate(BaseModel):
    valor: str | None = Field(default=None, min_length=1, max_length=100)
    texto: str | None = Field(default=None, min_length=1, max_length=500)
    orden: int | None = Field(default=None, gt=0)
    es_otro: bool | None = None
    activo: bool | None = None


class PreguntaOpcionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    pregunta_id: UUID
    valor: str
    texto: str
    orden: int
    es_otro: bool
    activo: bool
    creado_en: datetime