# app/schemas/campana.py
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import CanalCampana, EstadoCampana


class CampanaBase(BaseModel):
    nombre: str = Field(min_length=1, max_length=200)
    codigo: str | None = Field(default=None, max_length=80)

    canal: CanalCampana

    descripcion: str | None = None
    mensaje_invitacion: str | None = None
    instrucciones_campo: str | None = None

    configuracion: dict | None = None

    fecha_inicio_planificada: datetime | None = None
    fecha_fin_planificada: datetime | None = None

    @model_validator(mode="after")
    def validar_fechas_planificadas(self):
        if (
            self.fecha_inicio_planificada is not None
            and self.fecha_fin_planificada is not None
            and self.fecha_inicio_planificada > self.fecha_fin_planificada
        ):
            raise ValueError(
                "La fecha de inicio planificada no puede ser posterior "
                "a la fecha de fin planificada."
            )

        return self


class CampanaCreate(CampanaBase):
    investigacion_id: UUID
    muestra_id: UUID
    encuesta_id: UUID

    estado: EstadoCampana = EstadoCampana.BORRADOR


class CampanaUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=200)
    codigo: str | None = Field(default=None, max_length=80)

    canal: CanalCampana | None = None

    descripcion: str | None = None
    mensaje_invitacion: str | None = None
    instrucciones_campo: str | None = None

    configuracion: dict | None = None

    fecha_inicio_planificada: datetime | None = None
    fecha_fin_planificada: datetime | None = None

    activo: bool | None = None

    @model_validator(mode="after")
    def validar_fechas_planificadas(self):
        if (
            self.fecha_inicio_planificada is not None
            and self.fecha_fin_planificada is not None
            and self.fecha_inicio_planificada > self.fecha_fin_planificada
        ):
            raise ValueError(
                "La fecha de inicio planificada no puede ser posterior "
                "a la fecha de fin planificada."
            )

        return self


class CampanaResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    investigacion_id: UUID
    muestra_id: UUID
    encuesta_id: UUID

    nombre: str
    codigo: str | None

    estado: EstadoCampana
    canal: CanalCampana

    fecha_inicio_planificada: datetime | None
    fecha_fin_planificada: datetime | None

    activo: bool


class CampanaRead(CampanaResumen):
    descripcion: str | None
    mensaje_invitacion: str | None
    instrucciones_campo: str | None

    configuracion: dict | None

    fecha_inicio_real: datetime | None
    fecha_fin_real: datetime | None

    creado_en: datetime
    actualizado_en: datetime