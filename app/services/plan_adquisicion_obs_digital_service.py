# app\services\plan_adquisicion_obs_digital_service.py

from __future__ import annotations

import json
import os

from google import genai
from google.genai import types

from app.schemas.planificador_adquisicion_observacion_digital import (
    PlanificadorAdquisicionObservacionDigitalInput,
    PropuestaPlanAdquisicionObservacionDigital,
)
from app.services.plan_adquisicion_observacion_digital import (
    PlanAdquisicionObservacionDigital,
)


class PlanificadorAdquisicionObservacionDigitalService:
    """
    Compila el Marco congelado de una ejecución de Observación Digital
    en un plan operativo de adquisición.

    No busca fuentes.
    No adquiere evidencia.
    No persiste datos.
    No modifica el Marco ni la identidad congelada.
    """

    def __init__(
        self,
        model: str | None = None,
    ) -> None:
        api_key = os.environ.get("GEMINI_API_KEY")

        self.client = (
            genai.Client(api_key=api_key)
            if api_key
            else None
        )
        self.model = model or os.getenv(
            "GEMINI_MODEL",
            "gemini-3.5-flash-lite",
        )

    def generar(
        self,
        entrada: PlanificadorAdquisicionObservacionDigitalInput,
    ) -> PlanAdquisicionObservacionDigital:
        if self.client is None:
            raise RuntimeError(
                "Gemini no está configurado para planificar la adquisición."
            )

        instrucciones = """
Sos el compilador del Marco de Observación Digital de DATOS.

Tu única tarea es transformar el Marco recibido en términos concretos
que permitan construir búsquedas públicas posteriores.

NO estás investigando.
NO estás buscando fuentes.
NO estás analizando evidencia.
NO debés aportar conocimiento externo.
NO debés completar información que no aparezca en el Marco.
NO debés inventar lugares, organizaciones, actores, temas, cargos,
alias, cuentas, plataformas ni relaciones.

REGLAS

1. Extraé como contextos únicamente referencias explícitas del Marco
   que ayuden a delimitar dónde o en qué contexto buscar.

2. Extraé como dimensiones únicamente temas, ámbitos de actividad,
   roles o facetas explícitas del Marco que sean útiles como términos
   para localizar contenido relacionado con la identidad observada.

   No incluyas como dimensiones tipos de aparición o evidencia
   (por ejemplo publicaciones, menciones, etiquetas o referencias),
   métricas o formas de interacción, ni operaciones analíticas
   posteriores sobre la conversación observada.

3. Conservá los nombres propios y expresiones útiles para búsqueda
   sin reemplazarlos por conocimiento externo.

4. No devuelvas la identidad observada dentro de contextos ni
   dimensiones. Las identidades son administradas separadamente
   por DATOS.

5. No conviertas restricciones interpretativas, tipos de evidencia,
   métricas, formas de interacción ni instrucciones de análisis
   posteriores en términos de búsqueda.

6. No agregues sinónimos, equivalencias, variantes ni conceptos
   que no estén expresados en el Marco.

7. Si una categoría no contiene elementos explícitos suficientes,
   devolvé una lista vacía.

8. Respondé únicamente con la estructura JSON solicitada.

El Marco manda. Tu función es estructurarlo, no ampliarlo.
"""

        payload = entrada.model_dump(
            mode="json",
            exclude_none=True,
        )

        prompt = (
            instrucciones
            + "\n\nDATOS DE ENTRADA:\n"
            + json.dumps(
                payload,
                ensure_ascii=False,
                default=str,
            )
        )

        respuesta = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.0,
                response_mime_type="application/json",
                # response_schema=PropuestaPlanAdquisicionObservacionDigital,
            ),
        )

        if not respuesta.text:
            raise RuntimeError(
                "Gemini no devolvió un plan de adquisición interpretable."
            )

        propuesta = (
            PropuestaPlanAdquisicionObservacionDigital.model_validate_json(
                respuesta.text
            )
        )

        return PlanAdquisicionObservacionDigital(
            identidades=list(entrada.identidades),
            contextos=self._sin_duplicados(propuesta.contextos),
            dimensiones=self._sin_duplicados(propuesta.dimensiones),
        )

    @staticmethod
    def _sin_duplicados(valores: list[str]) -> list[str]:
        resultado: list[str] = []
        vistos: set[str] = set()

        for valor in valores:
            limpio = valor.strip()

            if not limpio:
                continue

            clave = limpio.casefold()

            if clave in vistos:
                continue

            vistos.add(clave)
            resultado.append(limpio)

        return resultado