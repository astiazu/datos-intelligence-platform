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
    DimensionContextual,
    EvidenciaHallazgo,
    HallazgoSemantico,
    HallazgosContextuales,
    HallazgosUniversales,
    IdentidadAnalisisSemantico,
    ResultadoSemanticoV1,
)
from app.services.semantic.base import SemanticBackend

from app.schemas.clasificacion_observatorio import (
    ClasificacionEvidenciaObservatorio,
    ClasificacionObservatorio,
    validar_cobertura_clasificacion,
)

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


class DimensionContextualLLM(BaseModel):
    nombre: str
    descripcion: str | None = None
    hallazgos: list[HallazgoLLM] = Field(default_factory=list)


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
    dimensiones_contextuales: list[DimensionContextualLLM] = Field(default_factory=list)

class InterpretacionObservatorioLLM(InterpretacionLLM):
    clasificaciones: list[ClasificacionEvidenciaObservatorio]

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

    def analizar_observatorio(self, entrada: EntradaSemantica):
        if (
            (entrada.contexto.metadata or {}).get("modo_analisis")
            != "OBSERVATORIO_DIGITAL"
        ):
            raise ValueError(
                "La clasificación individual requiere modo OBSERVATORIO_DIGITAL."
            )

        resultado, clasificacion = self._analizar_interno(
            entrada,
            clasificar_individual=True,
        )

        return resultado, clasificacion

    def analizar(
        self,
        entrada: EntradaSemantica,
    ) -> ResultadoSemanticoV1:
        resultado, _ = self._analizar_interno(
            entrada,
            clasificar_individual=False,
        )
        return resultado

    def _analizar_interno(
        self,
        entrada: EntradaSemantica,
        *,
        clasificar_individual: bool,
    ) -> tuple[ResultadoSemanticoV1, ClasificacionObservatorio | None]:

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

        modo_observatorio = (
            (entrada.contexto.metadata or {}).get("modo_analisis")
            == "OBSERVATORIO_DIGITAL"
        )

        if modo_observatorio:
            for item, contenido in zip(payload["evidencias"], entrada.contenidos):
                item["fecha_origen"] = (
                    contenido.fecha_origen.isoformat()
                    if contenido.fecha_origen else None
                )
                item["contenido_padre_id"] = (
                    str(contenido.contenido_padre_id)
                    if contenido.contenido_padre_id else None
                )

        if clasificar_individual and not modo_observatorio:
            raise ValueError(
                "La clasificación individual requiere modo Observatorio."
            )

        prompt = self._construir_prompt(payload)

        if modo_observatorio:
            prompt += self._instrucciones_observatorio()

        if clasificar_individual:
            prompt += """

            CLASIFICACIÓN INDIVIDUAL OBLIGATORIA

            Además de los hallazgos, devolvé exactamente una clasificación
            por cada contenido_id recibido.

            
            VALORACIONES POR DESTINATARIO

            Una clasificación corresponde a una intervención, pero esa
            intervención puede contener valoraciones hacia varios
            destinatarios diferentes.

            Completá valoraciones_por_destinatario con una entrada
            independiente por cada destinatario efectivamente valorado.

            Para cada entrada indicá:
            - destinatario: actor, institución, lugar o entidad valorada;
            - valoracion: POSITIVO, NEGATIVO, NEUTRO, MIXTO o INDETERMINABLE;
            - fundamento: explicación basada en el contenido recibido.

            No confundas una mención con una valoración.
            No atribuyas a la identidad observada críticas dirigidas
            exclusivamente a otros actores.

            Una valoración MIXTO corresponde a evaluaciones contrapuestas
            sobre un mismo destinatario, no a valoraciones diferentes
            sobre destinatarios distintos.

            Si no existe ninguna valoración dirigida identificable,
            devolvé valoraciones_por_destinatario como lista vacía.

            Conservá los campos históricos valoracion_dirigida,
            destinatario y fundamento_valoracion.
            No los sustituyas por la nueva lista.

            La lista nueva debe ser coherente con los campos históricos
            cuando éstos expresen una valoración identificable.

            No dupliques destinatarios dentro de una intervención.
            No inventes valoraciones para completar categorías.

            Separá:
            - valoración dirigida hacia la identidad observada;
            - tono emocional general;
            - destinatario de la valoración;
            - recursos expresivos: ironía, sarcasmo, humor, burla y cinismo;
            - posturas comunicativas: crítica, elogio, reclamo,
            apoyo explícito, rechazo explícito, pregunta y descripción.

            No confundas crítica con sarcasmo.
            No conviertas automáticamente una expresión afectuosa en apoyo
            hacia la identidad observada.

            INDETERMINABLE no equivale a NEUTRO.

            Si identificás recursos expresivos, justificá la interpretación
            mediante el contenido recibido. No inventes señales.

            No omitas ni dupliques contenido_id.
            """

        response = self._client.models.generate_content(
            model=self._model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                response_mime_type="application/json",
                response_schema=(
                    InterpretacionObservatorioLLM
                    if clasificar_individual
                    else InterpretacionLLM
                ),
            ),
        )

        if not response.text:
            raise RuntimeError(
                "Gemini no devolvió contenido interpretable."
            )

        if clasificar_individual:
            interpretacion = InterpretacionObservatorioLLM.model_validate_json(
                response.text
            )
            clasificacion = ClasificacionObservatorio(
                clasificaciones=interpretacion.clasificaciones
            )
            validar_cobertura_clasificacion(
                clasificacion,
                {contenido.contenido_id for contenido in entrada.contenidos},
            )
        else:
            interpretacion = InterpretacionLLM.model_validate_json(
                response.text
            )
            clasificacion = None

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

        resultado_semantico = ResultadoSemanticoV1(
            identidad_analisis=identidad,
            hallazgos_universales=hallazgos_universales,
            hallazgos_contextuales=HallazgosContextuales(
                contexto_interpretado=(
                    interpretacion.contexto_interpretado
                ),
                dimensiones_contextuales=(
                    [
                        DimensionContextual(
                            nombre=dimension.nombre,
                            descripcion=dimension.descripcion,
                            origen="MODELO_SEMANTICO",
                            hallazgos=self._convertir_hallazgos(
                                dimension.hallazgos, ids_validos,
                            ),
                        )
                        for dimension in interpretacion.dimensiones_contextuales
                        if modo_observatorio
                    ]
                ),
            ),
        )
        return resultado_semantico, clasificacion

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

    @staticmethod
    def _instrucciones_observatorio() -> str:
        return """

MODO OBSERVATORIO DIGITAL (sólo cuando el contexto lo solicita):
Si el contexto incluye estructura_conversacional, utilizala para
interpretar las respuestas dentro de su conversación.

Una referencia_respuesta representa una relación conversacional
declarada o recuperada desde la fuente de origen.

No constituye por sí sola un vínculo padre verificado ni garantiza
que el contenido original al que responde esté disponible.

La interpretación debe respetar el nivel de verificación
y la procedencia de cada relación conversacional.

No interpretes automáticamente una respuesta dirigida a otro usuario
como una valoración sobre la identidad observada.

Diferenciá las opiniones sobre la identidad observada de las críticas
a otros participantes, medios, autoridades o instituciones.

Si no hay contexto suficiente para identificar el destinatario,
clasificá la valoración dirigida como INDETERMINABLE.

El Marco de análisis determina la identidad observada y el objeto de
interpretación. No confundas una valoración general con una valoración
hacia esa identidad. No clasifiques ausencia de opinión como neutralidad.
En dimensiones_contextuales devolvé, cuando haya evidencia suficiente:
- valoraciones dirigidas: etiqueta con formato
  'DESTINATARIO | POSITIVO/NEGATIVO/NEUTRO/MIXTO/NO_DETERMINABLE';
- señales expresivas (ironía, sarcasmo o cinismo), únicamente si son
  observables y sin inferir intenciones psicológicas.
No infieras el destinatario a partir de una reacción o emoji ambiguo.
Una felicitación a todas las listas no es apoyo individual automático.
Cada hallazgo debe referenciar contenido_id válidos y tener descripción
que explique el fundamento. No inventes fechas, autores ni cantidades.
No extrapoles porcentajes al público general.
Si no hay evidencia suficiente, dejá la dimensión sin hallazgos.
"""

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

