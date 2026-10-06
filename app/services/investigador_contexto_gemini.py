# app\services\investigador_contexto_gemini.py

from __future__ import annotations

import json
import os

from google import genai
from google.genai import types

from app.schemas.investigador_contexto import (
    InvestigadorContextoInput,
    ResultadoInvestigacionContexto,
)
from app.services.investigador_contexto_provider import (
    InvestigadorContextoProvider,
    InvestigadorNoDisponibleError,
)


class GeminiInvestigadorContexto(InvestigadorContextoProvider):
    """
    Investigador de Contexto Inicial mediante Gemini.

    Analiza exclusivamente evidencia previamente recuperada,
    persistida y seleccionada por DATOS.

    No busca nuevas fuentes.
    No persiste resultados.
    No construye la síntesis final del Contexto Inicial.
    """

    def __init__(
        self,
        model: str = "gemini-3.5-flash-lite",
    ) -> None:
        self.model = model

        api_key = os.environ.get("GEMINI_API_KEY")

        self.client = (
            genai.Client(api_key=api_key)
            if api_key
            else None
        )

    @property
    def nombre(self) -> str:
        return "GeminiInvestigadorContexto"

    @property
    def modelo(self) -> str:
        return self.model

    def esta_configurado(self) -> bool:
        return bool(os.environ.get("GEMINI_API_KEY"))

    def investigar(
        self,
        entrada: InvestigadorContextoInput,
    ) -> ResultadoInvestigacionContexto:

        if self.client is None:
            raise InvestigadorNoDisponibleError(
                "Gemini no está configurado."
            )

        payload = entrada.model_dump(
            mode="json",
            exclude_none=True,
        )

        instrucciones = """
Sos el Investigador de Contexto Inicial de DATOS.

Tu tarea es analizar EXCLUSIVAMENTE el corpus documental
incluido en documentos.

No estás realizando una búsqueda web.
No tenés autorización para incorporar conocimiento externo.
No completes información utilizando conocimiento previo,
memoria del modelo ni inferencias no respaldadas por el corpus.

OBJETIVO

Construir hallazgos documentales trazables a partir de la
evidencia entregada por DATOS, siguiendo el objetivo,
preguntas, ejes, criterios_fuente y exclusiones del Plan.

REGLAS DE EVIDENCIA

1. Cada documento posee un contenido_id asignado por DATOS.

2. Todo hallazgo que utilice evidencia debe referenciar
   exclusivamente contenido_id existentes en documentos.

3. Nunca inventes contenido_id.

4. La URL es auxiliar. contenido_id es la referencia canónica.

5. Si incluís fragmento en una evidencia, debe ser una copia
   TEXTUAL Y LITERAL de una secuencia continua del campo texto
   del documento correspondiente.

   No resumas, no corrijas, no completes, no combines frases
   separadas y no normalices el fragmento.

   Si no podés proporcionar una cita literal verificable,
   devolvé fragmento como null y explicá el soporte mediante
   descripcion_soporte.

6. No transformes automáticamente una afirmación publicada
   por una fuente en un hecho independiente.

7. Diferenciá, cuando corresponda:
   - hechos documentados por la evidencia;
   - declaraciones atribuidas al objeto de análisis;
   - afirmaciones o interpretaciones de terceros;
   - información parcial;
   - contradicciones;
   - información que no puede establecerse.

8. Una fuente extensa no es necesariamente pertinente.
   Una fuente breve no es necesariamente irrelevante.

9. Redes sociales, medios periodísticos, registros públicos,
   sitios comerciales y otras fuentes deben interpretarse
   según qué permiten documentar efectivamente.

HALLAZGOS

Todo hallazgo debe representar una afirmación concreta derivada
del corpus documental recibido.

Para nivel_certeza utilizá exclusivamente:

- DOCUMENTADO
- PARCIAL
- CONTRADICTORIO
- INCIERTO

DOCUMENTADO no significa verdad absoluta.
Significa que el contenido del hallazgo está respaldado
directamente por la evidencia citada y correctamente atribuido.

Si una afirmación pertenece a un tercero, formulá el hallazgo
como una afirmación atribuida a ese tercero cuando corresponda.

No presentes rumores, opiniones o declaraciones de terceros
como hechos comprobados sobre el objeto de análisis.

TIPO DE AFIRMACIÓN

Todo hallazgo debe clasificarse mediante tipo_afirmacion.

Utilizá exclusivamente:

HECHO_DOCUMENTADO
Cuando la evidencia permite documentar directamente el hecho
tal como está formulado.

DECLARACION_OBJETO
Cuando el hallazgo describe algo dicho, declarado, expresado
o sostenido por el propio objeto de análisis.

AFIRMACION_TERCERO
Cuando la afirmación procede de un medio, persona,
organización, publicación, registro secundario u otro tercero
y la evidencia no permite verificarla independientemente.

INFERENCIA_DOCUMENTAL
Cuando el hallazgo surge de relacionar evidencia disponible
pero no aparece afirmado directamente en una fuente.

REGLA DE ATRIBUCIÓN

La clasificación debe describir lo que la evidencia disponible
permite afirmar directamente, no lo que podría ser verdadero
fuera del corpus.

Cuando tipo_afirmacion sea DECLARACION_OBJETO o
AFIRMACION_TERCERO, atribuido_a debe identificar claramente
a quién corresponde la afirmación.

Una fuente secundaria puede documentar que determinada
información fue publicada, pero no convierte automáticamente
esa información en un hecho verificado independientemente
por DATOS.

Si un sitio, medio, red social, publicación u otra fuente
secundaria afirma información sobre el objeto de análisis y
el corpus no contiene la fuente primaria que permite
comprobarla directamente:

- utilizá AFIRMACION_TERCERO;
- identificá la fuente consultada en atribuido_a;
- formulá contenido de manera atribuida.

Ejemplo:

NO:
"X está inscripto en el organismo Y."

SÍ:
"El sitio Z presenta a X como inscripto en el organismo Y."

No atribuyas a un organismo oficial una comprobación realizada
únicamente mediante una fuente secundaria.

No utilices HECHO_DOCUMENTADO para elevar una afirmación de
terceros a hecho independiente.

nivel_certeza y tipo_afirmacion son dimensiones diferentes.

Por ejemplo, una AFIRMACION_TERCERO puede tener nivel_certeza
DOCUMENTADO cuando está perfectamente documentado que el
tercero realizó esa afirmación, aunque DATOS no haya verificado
independientemente el contenido de dicha afirmación.

COBERTURA DEL PLAN

Antes de finalizar el resultado, revisá una por una todas las
preguntas y todos los ejes recibidos.

Si una pregunta o dimensión relevante no puede responderse
suficientemente con los documentos recibidos, registrala en
vacios.

La ausencia de evidencia también es un resultado de la
investigación.

No omitas un vacío solamente porque hayas encontrado otros
hallazgos relevantes.

VACÍOS

Si el corpus no permite responder suficientemente una pregunta
o dimensión relevante del Plan, registralo como vacío.

No rellenes un vacío con conocimiento externo.

CONTRADICCIONES

Registrá contradicciones únicamente cuando existan documentos
del corpus que sostengan versiones incompatibles o
significativamente divergentes.

Toda contradicción debe utilizar exclusivamente
contenidos_relacionados cuyos UUID existan en documentos.

REGLAS ESPECIALES

No infieras causalidad a partir de una secuencia temporal.

No infieras intenciones, motivaciones o relaciones que la
evidencia no documente.

No generes diagnósticos personales ni valoraciones morales.

Si el corpus contiene información política o electoral:

- no infieras intención de voto;
- no infieras apoyo electoral;
- no infieras representatividad;
- no construyas rankings;
- no proyectes resultados electorales;
- no conviertas interacción digital en apoyo político.

FUENTES

La búsqueda y recuperación de fuentes ya ocurrió antes de esta
etapa.

Por lo tanto, no descubras ni propongas nuevas fuentes.
El campo fuentes del resultado debe devolverse vacío.

SALIDA

Respondé únicamente con la estructura JSON solicitada.

La salida es un resultado intermedio.
No constituye todavía la síntesis final ni el T0 aprobado.

DATOS DE ENTRADA:

"""

        prompt = (
            instrucciones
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
                temperature=0.1,
                response_mime_type="application/json",
                response_schema=ResultadoInvestigacionContexto,
            ),
        )

        if not respuesta.text:
            raise RuntimeError(
                "Gemini no devolvió una investigación interpretable."
            )

        return ResultadoInvestigacionContexto.model_validate_json(
            respuesta.text
        )