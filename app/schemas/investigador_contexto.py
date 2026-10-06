# app\schemas\investigador_contexto.py

from __future__ import annotations

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field, HttpUrl
from enum import Enum

TextoNoVacio = Annotated[str, Field(min_length=1)]

class TipoAfirmacionContexto(str, Enum):
    """
    Naturaleza epistemológica de la afirmación producida
    por el Investigador.

    Describe QUÉ está afirmando el hallazgo.
    No determina por sí sola si el hallazgo es verdadero.
    """

    HECHO_DOCUMENTADO = "HECHO_DOCUMENTADO"
    DECLARACION_OBJETO = "DECLARACION_OBJETO"
    AFIRMACION_TERCERO = "AFIRMACION_TERCERO"
    INFERENCIA_DOCUMENTAL = "INFERENCIA_DOCUMENTAL"

class InvestigarContextoRequest(BaseModel):
    """
    Contrato de entrada de la API.

    El cliente identifica el plan que desea investigar.
    El resto de la información se obtiene desde la base de datos.
    """

    plan_id: UUID

class DocumentoInvestigadorContexto(BaseModel):
    """
    Evidencia física controlada por DATOS y habilitada para
    ser analizada por el Investigador.

    El contenido_id es la referencia canónica que el modelo
    debe utilizar al respaldar hallazgos.
    """

    contenido_id: UUID
    ingesta_id: UUID
    contexto_fuente_id: UUID
    fuente_id: UUID

    fuente: str = Field(min_length=1)

    url: HttpUrl | None = None
    titulo: str | None = None

    texto: TextoNoVacio

    fecha_origen: datetime | None = None
    autor: str | None = None

    consulta: str | None = None
    eje: str | None = None
    pregunta: str | None = None

class InvestigadorContextoInput(BaseModel):
    """
    Información interna entregada al Investigador.

    Se construye exclusivamente a partir del estado persistido
    del Contexto Inicial y de su Plan de Investigación.
    """

    contexto_id: UUID
    plan_id: UUID

    objeto_analisis: str = Field(min_length=1, max_length=300)
    ambito: str | None = Field(default=None, max_length=300)
    proposito: str | None = None

    objetivo: TextoNoVacio

    preguntas: list[TextoNoVacio] = Field(default_factory=list)
    ejes: list[TextoNoVacio] = Field(default_factory=list)
    criterios_fuente: list[TextoNoVacio] = Field(default_factory=list)
    exclusiones: list[TextoNoVacio] = Field(default_factory=list)

    documentos: list[DocumentoInvestigadorContexto] = Field(
        default_factory=list
    )

class FuenteEncontradaContexto(BaseModel):
    """
    Fuente candidata encontrada durante la investigación.

    Una fuente encontrada todavía no constituye por sí misma
    un hecho ni un hallazgo validado.
    """

    url: HttpUrl

    titulo: str | None = None
    tipo: str | None = None

    medio_o_emisor: str | None = None
    autor: str | None = None

    publicado_en: datetime | None = None

    descripcion: str | None = None

    consulta_o_busqueda: str | None = None


class EvidenciaHallazgoContexto(BaseModel):
    """
    Referencia concreta a evidencia física previamente
    entregada al Investigador.

    contenido_id es la referencia canónica.
    La URL es sólo información auxiliar para lectura humana.
    """

    contenido_id: UUID

    url: HttpUrl | None = None

    fragmento: str | None = None

    descripcion_soporte: str | None = None


class HallazgoInvestigacionContexto(BaseModel):
    """
    Afirmación extraída de la investigación.

    Debe distinguir claramente lo documentado de aquello
    que permanece incierto, contradictorio o incompleto.
    """

    contenido: TextoNoVacio

    categoria: str | None = None

    tipo_afirmacion: TipoAfirmacionContexto

    atribuido_a: str | None = Field(
        default=None,
        description=(
            "Persona, organización, medio, registro o fuente a la que "
            "debe atribuirse la afirmación cuando no constituye un hecho "
            "directamente documentado por evidencia primaria."
        ),
    )

    nivel_certeza: str = Field(
        description=(
            "Clasificación epistemológica del hallazgo. "
            "Valores esperados: DOCUMENTADO, PARCIAL, "
            "CONTRADICTORIO o INCIERTO."
        )
    )

    evidencias: list[EvidenciaHallazgoContexto] = Field(
        default_factory=list
    )


class VacioInvestigacionContexto(BaseModel):
    """
    Pregunta, tema o información relevante que la investigación
    no logró resolver suficientemente.
    """

    descripcion: TextoNoVacio

    relacionado_con: str | None = None


class ContradiccionInvestigacionContexto(BaseModel):
    """
    Registra desacuerdos relevantes entre fuentes sin decidir
    automáticamente cuál versión es verdadera.
    """

    descripcion: TextoNoVacio

    contenidos_relacionados: list[UUID] = Field(
        default_factory=list
    )


class ResultadoInvestigacionContexto(BaseModel):
    """
    Resultado estructurado del Investigador.

    No constituye todavía la síntesis final del Contexto Inicial.
    """

    fuentes: list[FuenteEncontradaContexto] = Field(
        default_factory=list
    )

    hallazgos: list[HallazgoInvestigacionContexto] = Field(
        default_factory=list
    )

    vacios: list[VacioInvestigacionContexto] = Field(
        default_factory=list
    )

    contradicciones: list[ContradiccionInvestigacionContexto] = Field(
        default_factory=list
    )