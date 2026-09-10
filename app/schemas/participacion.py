# app/schemas/participacion.py
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import EstadoParticipacion


class ParticipacionCreate(BaseModel):
    campana_id: UUID
    muestra_miembro_id: UUID

    # Toda participación nace pendiente.
    estado: EstadoParticipacion = EstadoParticipacion.PENDIENTE

    referencia_externa: str | None = Field(
        default=None,
        max_length=200,
    )

    metadatos: dict | None = None


class ParticipacionUpdate(BaseModel):
    referencia_externa: str | None = Field(
        default=None,
        max_length=200,
    )

    metadatos: dict | None = None

    activo: bool | None = None


class ParticipacionResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    campana_id: UUID
    muestra_miembro_id: UUID

    estado: EstadoParticipacion
    intentos_contacto: int

    fecha_primer_contacto: datetime | None
    fecha_inicio: datetime | None
    fecha_finalizacion: datetime | None

    activo: bool


class ParticipacionRead(ParticipacionResumen):
    motivo_estado: str | None
    referencia_externa: str | None
    metadatos: dict | None

    creado_en: datetime
    actualizado_en: datetime


class ParticipacionEstadoRequest(BaseModel):
    motivo: str | None = None


class RegistrarContactoRequest(BaseModel):
    motivo: str | None = None