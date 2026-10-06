# .\app\schemas\entrada_semantica.py


from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class ContenidoSemantico(BaseModel):
    """
    Representación estable de una evidencia que puede ser
    entregada a un motor semántico.

    No depende de SQLAlchemy ni del canal de adquisición.
    """

    contenido_id: UUID

    contenido_padre_id: UUID | None = None
    actor_fuente_id: UUID | None = None

    tipo: str

    texto: str

    fecha_origen: datetime | None = None

    interacciones: dict[str, Any] | None = None

    truncado: bool = False

    confianza_extraccion: str | None = None


class ContextoAnalisisSemantico(BaseModel):
    """
    Información contextual disponible para orientar
    la interpretación de la evidencia.

    No contiene categorías específicas de un dominio.
    """

    contexto_id: UUID

    titulo: str | None = None
    descripcion: str | None = None

    tipo_contexto: str | None = None

    contenido_original: str | None = None

    marco_analisis: str | None = None

    metadata: dict[str, Any] | None = None


class EntradaSemantica(BaseModel):
    """
    Contrato completo de entrada al motor semántico.
    """

    ingesta_id: UUID
    fecha_captura: datetime    
    contexto: ContextoAnalisisSemantico

    contenidos: list[ContenidoSemantico] = Field(
        default_factory=list,
    )