# app\services\planificador_contexto_openai.py

from __future__ import annotations

import json
import os

from openai import OpenAI

from app.schemas.planificador_contexto import (
    PlanificadorContextoInput,
    PropuestaPlanInvestigacion,
)
from app.services.planificador_contexto_provider import (
    PlanificadorNoDisponibleError,
    PlanificadorProvider,
)


class OpenAIPlanificadorContexto(PlanificadorProvider):
    """
    Generador inteligente de planes de investigación
    para el Contexto Inicial de un Proyecto.

    Responsabilidades:
    - recibe PlanificadorContextoInput;
    - construye una propuesta de investigación contextual;
    - devuelve PropuestaPlanInvestigacion;
    - no conoce SQLAlchemy;
    - no consulta PostgreSQL;
    - no persiste planes;
    - no investiga fuentes;
    - no genera hallazgos.
    """

    def __init__(
        self,
        model: str = "gpt-5.6-luna",
    ) -> None:
        self.model = model

        api_key = os.environ.get("OPENAI_API_KEY")

        self.client = (
            OpenAI(api_key=api_key)
            if api_key
            else None
        )

    @property
    def nombre(self) -> str:
        return "OpenAIPlanificadorContexto"

    @property
    def modelo(self) -> str:
        return self.model

    @property
    def version(self) -> str:
        return self.model

    def esta_configurado(self) -> bool:
        return bool(os.environ.get("OPENAI_API_KEY"))

    def generar(
        self,
        entrada: PlanificadorContextoInput,
    ) -> PropuestaPlanInvestigacion:

        if self.client is None:
            raise PlanificadorNoDisponibleError(
                "OpenAI no está configurado."
            )

        payload = entrada.model_dump(
            mode="json",
            exclude_none=True,
        )

        instrucciones = """
Sos el planificador de investigación contextual de DATOS.

Tu tarea es diseñar un plan para construir el Contexto Inicial
de un Proyecto.

NO estás investigando todavía.
NO debés responder las preguntas del plan.
NO debés aportar hechos externos sobre el objeto de análisis.
NO debés inventar antecedentes, actores, acontecimientos ni datos.

Recibís únicamente:

- objeto de análisis;
- ámbito, cuando exista;
- propósito del proyecto.

A partir de esos datos debés decidir QUÉ conviene investigar.

OBJETIVO DEL PLAN

Construir una estrategia de investigación que permita posteriormente
obtener conocimiento inicial documentado, trazable y útil para el
propósito específico del Proyecto.

El plan debe adaptarse al objeto y propósito recibidos.
No utilices automáticamente una plantilla política, comercial,
institucional o de cualquier otro dominio.

REGLAS

1. El objetivo debe expresar con claridad qué conocimiento inicial
   necesita construir el Proyecto.

2. Las preguntas deben orientar la investigación posterior.
   No deben contener respuestas ni hechos asumidos.

3. Los ejes deben representar dimensiones relevantes para organizar
   la investigación.

4. Los criterios_fuente deben indicar qué características deberían
   tener las fuentes apropiadas para este Proyecto.

5. Las exclusiones deben identificar información o enfoques que
   podrían introducir ruido, inferencias injustificadas o desvíos
   respecto del propósito.

6. No inventes información sobre el objeto de análisis.

7. No presupongas hechos que todavía deben ser investigados.

8. No confundas información publicada con hechos comprobados.

9. El plan debe permitir detectar contradicciones, vacíos e
   incertidumbres cuando sean relevantes.

10. Evitá preguntas redundantes o excesivamente genéricas cuando
    el objeto, ámbito o propósito permitan formular preguntas más
    específicas.

11. No generes conclusiones, diagnósticos, rankings ni predicciones.

12. Si el objeto pertenece a un ámbito político o electoral,
    el plan puede investigar antecedentes, actores, temas,
    acontecimientos, declaraciones y contexto documentado,
    pero no debe inferir intención de voto, apoyo electoral,
    posicionamiento competitivo ni resultados futuros.

13. Respondé únicamente con la estructura JSON solicitada.

IMPORTANTE

Este componente solamente PLANIFICA.

La búsqueda de fuentes, la extracción de evidencia, la construcción
de hallazgos y la síntesis del Contexto Inicial corresponden a etapas
posteriores del motor DATOS.
"""

        respuesta = self.client.responses.create(
            model=self.model,
            instructions=instrucciones,
            input=json.dumps(
                payload,
                ensure_ascii=False,
                default=str,
            ),
            text={
                "format": {
                    "type": "json_schema",
                    "name": "propuesta_plan_investigacion_contexto",
                    "strict": True,
                    "schema": (
                        PropuestaPlanInvestigacion.model_json_schema()
                    ),
                }
            },
        )

        if not respuesta.output_text:
            raise RuntimeError(
                "OpenAI no devolvió una propuesta de plan interpretable."
            )

        return PropuestaPlanInvestigacion.model_validate_json(
            respuesta.output_text
        )