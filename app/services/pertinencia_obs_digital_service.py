# app\services\pertinencia_obs_digital_service.py

from __future__ import annotations

import os

from google import genai
from google.genai import types

from app.schemas.pertinencia_obs_digital import (
    PertinenciaObsDigitalInput,
    ResultadoPertinenciaObsDigital,
)


class PertinenciaObsDigitalService:
    def __init__(self) -> None:
        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY no configurada"
            )

        self.client = genai.Client(api_key=api_key)
        self.modelo = os.getenv(
            "GEMINI_MODEL",
            "gemini-3.5-flash-lite",
        )

    def evaluar(
        self,
        entrada: PertinenciaObsDigitalInput,
    ) -> ResultadoPertinenciaObsDigital:
        prompt = self._construir_prompt(entrada)

        respuesta = self.client.models.generate_content(
            model=self.modelo,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.0,
                response_mime_type="application/json",
                # response_schema=ResultadoPertinenciaObsDigital,
            ),
        )

        if not respuesta.text:
            raise RuntimeError(
                "Gemini no devolvió contenido "
                "para evaluar pertinencia"
            )

        return ResultadoPertinenciaObsDigital.model_validate_json(
            respuesta.text
        )

    def _construir_prompt(
        self,
        entrada: PertinenciaObsDigitalInput,
    ) -> str:
        identidades = "\n".join(
            f"- {identidad}"
            for identidad in entrada.identidades
        )

        return f"""
Actuás exclusivamente como validador de pertinencia documental
para una Observación Digital de DATOS.

MARCO CONGELADO DE LA OBSERVACIÓN:
{entrada.marco_observacion}

IDENTIDADES CONGELADAS:
{identidades}

DOCUMENTO RECUPERADO:
URL:
{entrada.url}

TÍTULO:
{entrada.titulo or "(sin título)"}

CONTENIDO:
{entrada.contenido}

REGLAS OBLIGATORIAS:

1. Determiná si el documento constituye una aparición pertinente
   de alguna de las identidades congeladas dentro del Marco.

2. El Marco manda. No amplíes su alcance.

3. No uses conocimiento externo.

4. No inventes personas, lugares, relaciones, hechos,
   cuentas, autores, fechas ni contexto.

5. identidad_encontrada sólo puede contener exactamente una
   identidad de la lista congelada. Si ninguna puede establecerse,
   debe ser null.

6. pertinente debe ser false si la coincidencia de identidad
   corresponde razonablemente a un homónimo o si el documento
   carece de relación suficiente con el Marco.

7. Si pertinente es false:
   - identidad_encontrada debe ser null;
   - tipo_aparicion debe ser null.

8. Si pertinente es true, clasificá tipo_aparicion únicamente como:
   - PUBLICACION_PROPIA
   - MENCION_TEXTUAL
   - ETIQUETA
   - REFERENCIA_CONTEXTUAL_VERIFICADA
   - OTRA

9. PUBLICACION_PROPIA sólo corresponde cuando el documento permite
   establecer que la identidad es autora o emisora de la publicación.

10. No confundas una mención periodística, entrevista o referencia
    de terceros con una PUBLICACION_PROPIA.

11. No evalúes sentimiento, apoyo, aprobación, intención electoral,
    representatividad ni impacto.

12. fundamento debe ser breve y señalar qué evidencia textual del
    documento justifica la decisión.
13. Antes de decidir pertinencia, comprobá si el contenido
    recuperado contiene información documental sustantiva.

14. Un título, una URL, un menú de navegación, un pie de página
    o textos legales de una plataforma no constituyen por sí
    solos evidencia suficiente de una aparición textual.

15. Si el documento contiene únicamente esos elementos,
    pertinente debe ser false, identidad_encontrada debe ser
    null y tipo_aparicion debe ser null.

16. No confundas la existencia de una URL relacionada con
    la recuperación efectiva del contenido de esa publicación.

17. Si el documento corresponde a un video, no afirmes haber
    leído su contenido audiovisual o transcripción cuando
    sólo se recuperó HTML de la página.

18. Clasificá estado_identidad:
    - SUSTENTADA: el documento aporta elementos suficientes
      para vincular la aparición con la identidad observada.
    - AMBIGUA: existe coincidencia nominal, pero no elementos
      suficientes para resolver la identidad.
    - HOMONIMO: los elementos documentales indican que se
      trata de una persona distinta.
    - NO_ESTABLECIDA: no se identifica una aparición atribuible.

19. Clasificá relacion_marco:
    - SUSTENTADA: el contenido permite justificar la relación
      con el ámbito territorial, temático o institucional
      definido en el Marco.
    - INSUFICIENTE: esa relación no puede justificarse.

    No exijas una mención literal del territorio cuando
    exista otra vinculación documental verificable.

20. Clasificá suficiencia_documental:
    - SUFICIENTE: existe contenido sustantivo que permite
      evaluar la aparición.
    - INSUFICIENTE: sólo existen títulos, navegación,
      metadatos o fragmentos que no permiten evaluarla.

21. pertinente sólo puede ser true cuando:
    - estado_identidad es SUSTENTADA;
    - relacion_marco es SUSTENTADA;
    - suficiencia_documental es SUFICIENTE.

22. El fundamento debe explicar brevemente qué elementos
    documentales sustentan las clasificaciones. No afirmes
    verificaciones externas que no se realizaron.
        
Evaluá solamente el documento proporcionado respecto del Marco
y las identidades congeladas.
""".strip()



