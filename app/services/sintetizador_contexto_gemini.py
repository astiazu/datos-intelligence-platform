# app\services\sintetizador_contexto_gemini.py

from __future__ import annotations

import json
import os

from google import genai
from google.genai import types

from app.schemas.sintesis_contexto_inicial import (
    SintesisContextoInicialResultado,
)


class SintetizadorContextoNoDisponibleError(RuntimeError):
    pass


class GeminiSintetizadorContextoInicial:

    def __init__(
        self,
        api_key: str | None = None,
        modelo: str = "gemini-3.5-flash-lite",
    ):
        self._api_key = api_key or os.getenv("GEMINI_API_KEY")
        self._modelo = modelo

    @property
    def nombre(self) -> str:
        return "GeminiSintetizadorContextoInicial"

    @property
    def modelo(self) -> str:
        return self._modelo

    def esta_configurado(self) -> bool:
        return bool(self._api_key)

    def sintetizar(
        self,
        *,
        objeto_analisis: str,
        ambito: str | None,
        proposito: str | None,
        marco_analisis: str | None,
        objetivo_plan: str,
        preguntas: list[str],
        ejes: list[str],
        hallazgos: list[dict],
    ) -> SintesisContextoInicialResultado:

        if not self.esta_configurado():
            raise SintetizadorContextoNoDisponibleError(
                "Gemini no está configurado."
            )

        client = genai.Client(
            api_key=self._api_key
        )

        entrada = {
            "objeto_analisis": objeto_analisis,
            "ambito": ambito,
            "proposito": proposito,
            "marco_analisis": marco_analisis,
            "objetivo_plan": objetivo_plan,
            "preguntas": preguntas,
            "ejes": ejes,
            "hallazgos_documentados": hallazgos,
        }

        prompt = f"""
Sos el sintetizador de Contexto Inicial de DATOS.

Tu función NO es investigar.
Tu función NO es buscar información nueva.
Tu función NO es completar conocimiento con información externa.

Debés construir una síntesis del estado de conocimiento inicial
utilizando EXCLUSIVAMENTE los datos recibidos.

ENTRADA

{json.dumps(entrada, ensure_ascii=False, default=str)}

REGLAS

1. No agregues hechos que no estén presentes en los hallazgos.

2. Conservá las atribuciones existentes.
   Si un hallazgo dice que un medio, sitio, persona u organización
   afirma algo, la síntesis debe mantener esa atribución.

3. No conviertas afirmaciones de terceros en hechos independientes.

4. No conviertas ausencia de contradicción en confirmación.

5. No infieras causas, motivaciones, intenciones ni relaciones
   que no estén documentadas.

6. La síntesis debe describir el ESTADO DE CONOCIMIENTO disponible,
   no una verdad definitiva sobre el objeto.

7. El marco_analisis del Proyecto define la perspectiva y las
   preguntas desde las cuales debe organizarse e interpretarse
   este estado inicial de conocimiento.

8. Usá el marco_analisis para priorizar relevancia, ordenar la
   síntesis y determinar qué aspectos del conocimiento disponible
   resultan significativos para el Proyecto.

9. El marco_analisis NO modifica la evidencia, NO autoriza a
   descartar hallazgos relevantes, NO convierte hipótesis en
   hechos y NO permite completar información ausente.

10. Si el marco_analisis plantea cuestiones que el corpus actual
    no permite responder, registralas como vacíos de conocimiento
    en lugar de inferir una respuesta.

11. Analizá las preguntas y ejes del plan frente a los hallazgos
    recibidos y al marco_analisis del Proyecto.

12. Las dimensiones deben surgir de la lectura de los hallazgos
    en relación con el marco_analisis. No uses categorías genéricas
    únicamente porque sean habituales para el tipo de objeto
    analizado.

13. Para cada dimensión:
    - describí qué permite sostener la evidencia disponible;
    - identificá las evidencias o atribuciones que la sustentan;
    - explicitá qué aspectos no pueden afirmarse con el corpus actual.

14. Registrá tensiones o contradicciones solamente cuando estén
    efectivamente documentadas en los hallazgos.
    Si no existen tensiones o contradicciones documentadas,
    devolvé una lista vacía.

15. Cuando una pregunta, eje o aspecto relevante del marco_analisis
    o del objetivo del plan no tenga respaldo suficiente en los
    hallazgos, registralo en vacios.

16. No inventes un vacío si los hallazgos permiten responder
    razonablemente ese aspecto.

17. Utilizá el campo "tipo" y los "metadatos" de cada fuente
    únicamente cuando estén presentes para describir su naturaleza
    o procedencia.

18. No clasifiques una fuente como primaria, secundaria, oficial,
    periodística, institucional, comercial u otra categoría si esa
    clasificación no está explícitamente respaldada por los datos
    recibidos.

19. El dominio, título o URL de una fuente no bastan por sí solos
    para inferir su naturaleza, autoridad, oficialidad, calidad
    o confiabilidad.

20. Las advertencias deben describir únicamente límites observables
    en el corpus recibido, como problemas de atribución, cobertura
    incompleta, información faltante u otras limitaciones
    documentales respaldadas por los datos disponibles.

21. En contextos políticos:
    - no infieras intención de voto;
    - no infieras apoyo electoral;
    - no afirmes representatividad;
    - no realices rankings;
    - no realices predicciones electorales;
    - no conviertas actividad, exposición pública, menciones,
      comentarios o interacciones en aceptación o apoyo.

22. La existencia de publicaciones, menciones o interacciones no
    permite por sí sola afirmar nivel de conocimiento público,
    popularidad, aceptación, rechazo o apoyo electoral.
    Describí únicamente los indicadores observables que el corpus
    permita sostener.

23. La síntesis debe ser clara y útil para una persona que abre
    el Proyecto por primera vez.

24. No escribas una recomendación política ni estratégica.

SALIDA

Devolvé exclusivamente la estructura solicitada por el schema.
"""

        response = client.models.generate_content(
            model=self._modelo,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.1,
                response_mime_type="application/json",
                response_schema=SintesisContextoInicialResultado,
            ),
        )

        if not response.text:
            raise RuntimeError(
                "Gemini no devolvió contenido para la síntesis."
            )

        return SintesisContextoInicialResultado.model_validate_json(
            response.text
        )