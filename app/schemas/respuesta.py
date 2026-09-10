# app/schemas/respuesta.py
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class RespuestaCreate(BaseModel):
    participacion_id: UUID
    pregunta_id: UUID

    valor_texto: str | None = None
    valor_numerico: float | None = None
    valor_booleano: bool | None = None

    opcion_ids: list[UUID] = Field(
        default_factory=list,
    )

    @model_validator(mode="after")
    def validar_contenido(self):
        tiene_valor = (
            self.valor_texto is not None
            or self.valor_numerico is not None
            or self.valor_booleano is not None
            or bool(self.opcion_ids)
        )

        if not tiene_valor:
            raise ValueError(
                "La respuesta debe contener algún valor."
            )

        if len(self.opcion_ids) != len(set(self.opcion_ids)):
            raise ValueError(
                "No se permiten opciones duplicadas."
            )

        return self


class RespuestaUpdate(BaseModel):
    valor_texto: str | None = None
    valor_numerico: float | None = None
    valor_booleano: bool | None = None

    opcion_ids: list[UUID] | None = None
    @model_validator(mode="after")
    def validar_opciones_duplicadas(self):
        if self.opcion_ids is not None:
            if len(self.opcion_ids) != len(set(self.opcion_ids)):
                raise ValueError(
                    "No se permiten opciones duplicadas."
                )

        return self

class RespuestaOpcionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    opcion_id: UUID
    creado_en: datetime


class RespuestaResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    participacion_id: UUID
    pregunta_id: UUID

    valor_texto: str | None
    valor_numerico: float | None
    valor_booleano: bool | None


class RespuestaRead(RespuestaResumen):
    opciones: list[RespuestaOpcionRead]

    creado_en: datetime
    actualizado_en: datetime