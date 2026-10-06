# app\services\semantic\openai_backend.py

from __future__ import annotations

import json
import os

from openai import OpenAI

from app.schemas.entrada_semantica import EntradaSemantica
from app.schemas.resultado_semantico import ResultadoSemanticoV1
from app.services.semantic.base import SemanticBackend


class OpenAISemanticBackend(SemanticBackend):
    """
    Backend semántico experimental basado en OpenAI.

    Responsabilidades:
    - recibe EntradaSemantica;
    - realiza inferencia semántica;
    - devuelve ResultadoSemanticoV1;
    - no conoce SQLAlchemy;
    - no persiste resultados.
    """

    def __init__(
        self,
        model: str = "gpt-5.6-luna",
    ):
        self.client = OpenAI(
            api_key=os.environ.get("OPENAI_API_KEY"),
        )
        self.model = model

    @property
    def nombre(self) -> str:
        return "OpenAI"

    @property
    def version(self) -> str:
        return self.model

    def analizar(
        self,
        entrada: EntradaSemantica,
    ) -> ResultadoSemanticoV1:

        payload = {
            "ingesta_id": str(entrada.ingesta_id),
            "contexto": entrada.contexto.model_dump(
                mode="json",
            ),
            "contenidos": [
                contenido.model_dump(
                    mode="json",
                )
                for contenido in entrada.contenidos
            ],
        }

        instrucciones = """
Sos el motor semántico experimental de DATOS.

Analizás evidencia comunicacional normalizada.

REGLAS:

1. Trabajá exclusivamente sobre la evidencia recibida.

2. No supongas representatividad estadística.

3. No conviertas menciones en apoyo, rechazo, intención
   de compra, intención de voto ni ninguna otra conducta
   que el texto no exprese.

4. Diferenciá observación de interpretación.

5. Todo hallazgo debe conservar evidencia trazable mediante
   contenido_id.

6. No inventes contenido_id.

7. Detectá, cuando la evidencia lo permita:
   - temas y subtemas;
   - entidades;
   - posturas expresadas;
   - tono;
   - intención comunicativa;
   - problemas, necesidades o demandas;
   - patrones emergentes.

8. Usá el contexto para interpretar la evidencia, pero no
   fuerces categorías que no estén sustentadas.

9. Si existe marco_analisis, utilizalo como orientación,
   no como conclusión predeterminada.

10. Un hallazgo sin evidencia suficiente debe omitirse.

11. En contextos políticos:
    - no infieras intención de voto;
    - no determines quién está mejor posicionado;
    - no realices predicciones electorales;
    - no transformes comentarios espontáneos en medición
      del electorado.

12. Respondé únicamente con JSON válido.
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
                    "name": "resultado_semantico_datos_v1",
                    "strict": True,
                    "schema": ResultadoSemanticoV1.model_json_schema(),
                }
            },
        )

        return ResultadoSemanticoV1.model_validate_json(
            respuesta.output_text
        )
