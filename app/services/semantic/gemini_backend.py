# app\services\semantic\gemini_backend.py

from __future__ import annotations

import json
import os
from typing import Any
from uuid import UUID

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from app.schemas.entrada_semantica import EntradaSemantica
from app.schemas.resultado_semantico import (
    EvidenciaHallazgo,
    HallazgoSemantico,
    HallazgosContextuales,
    HallazgosUniversales,
    IdentidadAnalisisSemantico,
    ResultadoSemanticoV1,
)
from app.services.semantic.base import SemanticBackend


class EvidenciaLLM(BaseModel):
    contenido_id: str
    relacion: str = "SUSTENTA"
    confianza: float | None = Field(default=None, ge=0, le=1)


class HallazgoLLM(BaseModel):
    hallazgo_id: str
    etiqueta: str
    descripcion: str | None = None
    frecuencia: int | None = Field(default=None, ge=0)
    proporcion: float | None = Field(default=None, ge=0, le=1)
    confianza: float | None = Field(default=None, ge=0, le=1)
    evidencias: list[EvidenciaLLM] = Field(default_factory=list)


class InterpretacionLLM(BaseModel):
    temas: list[HallazgoLLM] = Field(default_factory=list)
    entidades: list[HallazgoLLM] = Field(default_factory=list)
    posturas_expresadas: list[HallazgoLLM] = Field(default_factory=list)
    tonos_sentimientos: list[HallazgoLLM] = Field(default_factory=list)
    intenciones_comunicativas: list[HallazgoLLM] = Field(default_factory=list)
    problemas_necesidades_demandas: list[HallazgoLLM] = Field(
        default_factory=list
    )
    patrones_emergentes: list[HallazgoLLM] = Field(default_factory=list)

    contexto_interpretado: str | None = None


class GeminiSemanticBackend(SemanticBackend):

    def __init__(
        self,
        model: str = "gemini-3.5-flash-lite",
    ) -> None:
        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise RuntimeError(
                "La variable de entorno GEMINI_API_KEY no está configurada."
            )

        self._client = genai.Client(api_key=api_key)
        self._model = model

    @property
    def nombre(self) -> str:
        return "GeminiSemanticBackend"

    @property
    def version(self) -> str:
        return "0.1.0"

    def analizar(
        self,
        entrada: EntradaSemantica,
    ) -> ResultadoSemanticoV1:

        if not entrada.contenidos:
            raise ValueError(
                "EntradaSemantica no contiene evidencias para analizar."
            )

        ids_validos = {
            str(contenido.contenido_id)
            for contenido in entrada.contenidos
        }

        payload = {
            "contexto": entrada.contexto.model_dump(
                mode="json",
                exclude_none=True,
            ),
            "evidencias": [
                {
                    "contenido_id": str(contenido.contenido_id),
                    "tipo": contenido.tipo,
                    "texto": contenido.texto,
                    "truncado": contenido.truncado,
                }
                for contenido in entrada.contenidos
            ],
        }

        prompt = self._construir_prompt(payload)

        response = self._client.models.generate_content(
            model=self._model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                response_mime_type="application/json",
                response_schema=InterpretacionLLM,
            ),
        )

        if not response.text:
            raise RuntimeError(
                "Gemini no devolvió contenido interpretable."
            )

        interpretacion = InterpretacionLLM.model_validate_json(
            response.text
        )

        hallazgos_universales = HallazgosUniversales(
            temas=self._convertir_hallazgos(
                interpretacion.temas,
                ids_validos,
            ),
            entidades=self._convertir_hallazgos(
                interpretacion.entidades,
                ids_validos,
            ),
            posturas_expresadas=self._convertir_hallazgos(
                interpretacion.posturas_expresadas,
                ids_validos,
            ),
            tonos_sentimientos=self._convertir_hallazgos(
                interpretacion.tonos_sentimientos,
                ids_validos,
            ),
            intenciones_comunicativas=self._convertir_hallazgos(
                interpretacion.intenciones_comunicativas,
                ids_validos,
            ),
            problemas_necesidades_demandas=self._convertir_hallazgos(
                interpretacion.problemas_necesidades_demandas,
                ids_validos,
            ),
            patrones_emergentes=self._convertir_hallazgos(
                interpretacion.patrones_emergentes,
                ids_validos,
            ),
        )

        identidad = IdentidadAnalisisSemantico(
            ingesta_id=entrada.ingesta_id,
            contexto_id=entrada.contexto.contexto_id,
            fecha_captura=entrada.fecha_captura,
            motor=self.nombre,
            version_motor=self.version,
            version_contrato="1.0",
            contenidos_recibidos=len(entrada.contenidos),
            contenidos_analizados=len(entrada.contenidos),
            contenidos_omitidos=0,
            estado="ANALIZADO",
            advertencias=[],
            configuracion={
                "proveedor": "Google Gemini",
                "modelo": self._model,
                "persistencia": False,
                "modo": "EXPERIMENTAL",
            },
        )

        return ResultadoSemanticoV1(
            identidad_analisis=identidad,
            hallazgos_universales=hallazgos_universales,
            hallazgos_contextuales=HallazgosContextuales(
                contexto_interpretado=(
                    interpretacion.contexto_interpretado
                ),
            ),
        )

    def _convertir_hallazgos(
        self,
        hallazgos: list[HallazgoLLM],
        ids_validos: set[str],
    ) -> list[HallazgoSemantico]:

        resultado: list[HallazgoSemantico] = []

        for hallazgo in hallazgos:
            evidencias_validas: list[EvidenciaHallazgo] = []

            for evidencia in hallazgo.evidencias:
                if evidencia.contenido_id not in ids_validos:
                    continue

                try:
                    contenido_id = UUID(evidencia.contenido_id)
                except ValueError:
                    continue

                evidencias_validas.append(
                    EvidenciaHallazgo(
                        contenido_id=contenido_id,
                        relacion=evidencia.relacion,
                        confianza=evidencia.confianza,
                    )
                )

            # Regla DATOS:
            # ningún hallazgo semántico sobre el corpus
            # sobrevive sin evidencia real.
            if not evidencias_validas:
                continue

            resultado.append(
                HallazgoSemantico(
                    hallazgo_id=hallazgo.hallazgo_id,
                    etiqueta=hallazgo.etiqueta,
                    descripcion=hallazgo.descripcion,
                    frecuencia=hallazgo.frecuencia,
                    proporcion=hallazgo.proporcion,
                    confianza=hallazgo.confianza,
                    metadata=None,
                    evidencias=evidencias_validas,
                )
            )

        return resultado

    def _construir_prompt(
        self,
        payload: dict[str, Any],
    ) -> str:

        datos = json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        )

        return f"""
Sos el motor semántico experimental de DATOS.

Analizá exclusivamente la evidencia proporcionada.
No agregues hechos externos ni conocimiento que no esté sustentado
por los textos recibidos.

OBJETIVO

Identificar, cuando exista evidencia suficiente:

- temas;
- entidades mencionadas;
- posturas expresadas explícitamente hacia temas o entidades;
- tonos o sentimientos observables;
- intenciones comunicativas;
- problemas, necesidades o demandas expresadas;
- patrones emergentes.

REGLAS DE EVIDENCIA

Cada hallazgo debe incluir uno o más contenido_id exactamente
iguales a los recibidos.

No inventes contenido_id.

No conviertas una mención en apoyo, rechazo, preferencia o intención.

No infieras características personales de los autores.

No atribuyas intenciones, motivaciones o finalidades psicológicas
a un autor salvo que estén expresadas explícitamente en la evidencia.

No conviertas acusaciones, denuncias, rumores o afirmaciones de los
participantes en hechos comprobados. Describilos como expresiones,
alegaciones o afirmaciones presentes en la evidencia.

No trates cantidad de comentarios como cantidad de personas.

No interpretes el corpus como una muestra representativa de una
población.

No produzcas rankings de personas, organizaciones u opciones.

No hagas predicciones electorales.

Si el contexto contiene actores políticos, describí solamente
lo explícitamente expresado en la evidencia.

Un texto truncado puede utilizarse únicamente para aquello que
sea observable en el fragmento disponible.

FRECUENCIA Y PROPORCIÓN

Usalas solamente cuando puedan justificarse con las evidencias
incluidas. Si no pueden determinarse responsablemente, devolvé null.

CONTEXTO INTERPRETADO

Describí brevemente qué parece estar siendo discutido u observado,
sin convertirlo en una conclusión sobre una población externa.

DATOS DE ENTRADA

{datos}
"""

