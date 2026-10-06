# app\schemas\cronologia_proyecto.py

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class CorteCronologiaProyecto(BaseModel):
    etiqueta: str
    tipo: str
    fecha_referencia: datetime

    contexto_inicial_id: UUID | None = None

    escucha_id: UUID | None = None
    escucha_nombre: str | None = None

    contexto_fuente_id: UUID | None = None
    contexto_fuente_titulo: str | None = None

    ingesta_id: UUID | None = None
    cantidad_registros: int | None = None

    resultado_semantico_id: UUID | None = None
    resultado_semantico_estado: str | None = None

    estado: str | None = None


class CronologiaProyecto(BaseModel):
    proyecto_id: UUID
    proyecto_nombre: str
    marco_analisis: str | None

    cantidad_cortes: int
    cortes: list[CorteCronologiaProyecto]