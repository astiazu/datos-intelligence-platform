# app\schemas\ejecucion_observacion_digital.py

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EjecucionObservacionDigitalCreate(BaseModel):
    fecha_desde: datetime
    fecha_hasta: datetime


class EjecucionObservacionDigitalRead(BaseModel):
    id: uuid.UUID
    observacion_digital_id: uuid.UUID

    numero_corte: int

    fecha_desde: datetime
    fecha_hasta: datetime

    estado: str

    marco_snapshot: dict
    identidad_snapshot: list

    iniciada_en: datetime | None
    finalizada_en: datetime | None
    creado_en: datetime

    model_config = ConfigDict(from_attributes=True)