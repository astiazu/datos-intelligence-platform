# app\schemas\documento_analisis_contexto.py

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class DocumentoAnalisisContexto(BaseModel):
    contenido_id: UUID
    ingesta_id: UUID
    contexto_fuente_id: UUID
    fuente_id: UUID

    fuente: str
    url: str | None = None
    titulo: str | None = None

    texto: str

    fecha_origen: datetime | None = None
    autor: str | None = None

    consulta: str | None = None
    eje: str | None = None
    pregunta: str | None = None