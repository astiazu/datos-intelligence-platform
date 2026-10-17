# app/services/semantic/gemini_relation_provider.py

from __future__ import annotations

import json
import os
import time
from typing import Any

from google import genai
from google.genai import types
from google.genai import errors

from app.services.semantic.relation_provider import (
    SemanticRelationProvider,
)


class GeminiRelationProvider(SemanticRelationProvider):
    """
    Implementación Gemini del resolvedor de relaciones
    y de la interpretación contextual de DATOS.

    Responsabilidades del proveedor:
    - interpretar relaciones semánticas entre hallazgos;
    - interpretar la estructura de un contexto;
    - clasificar evidencias respecto de ese contexto.

    DATOS conserva la responsabilidad de:
    - validar IDs;
    - verificar cobertura;
    - detectar conflictos;
    - deduplicar;
    - contar;
    - calcular proporciones;
    - construir gráficos.
    """

    def __init__(
        self,
        modelo: str = "gemini-3.5-flash-lite",
    ) -> None:
        self.modelo = modelo

    @property
    def nombre(self) -> str:
        return "GeminiRelationProvider"

    @property
    def version(self) -> str:
        return "1.2.1"

    # ============================================================
    # CLIENTE / JSON
    # ============================================================

    @staticmethod
    def _crear_cliente() -> genai.Client:
        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY no está configurada."
            )

        return genai.Client(api_key=api_key)

    @staticmethod
    def _generar_con_reintentos(
        client: genai.Client,
        *,
        model: str,
        contents: str,
        config: types.GenerateContentConfig,
        max_intentos: int = 4,
    ) -> Any:
        """
        Ejecuta una llamada a Gemini con reintentos controlados
        exclusivamente ante errores transitorios del proveedor.

        No reintenta errores funcionales, de autenticación,
        validación o configuración.

        Esperas:
        intento 1 -> inmediato
        intento 2 -> 2 s
        intento 3 -> 4 s
        intento 4 -> 8 s
        """

        for intento in range(1, max_intentos + 1):

            try:
                return client.models.generate_content(
                    model=model,
                    contents=contents,
                    config=config,
                )

            except errors.ServerError as exc:

                status_code = getattr(
                    exc,
                    "code",
                    None,
                )

                if status_code is None:
                    status_code = getattr(
                        exc,
                        "status_code",
                        None,
                    )

                errores_transitorios = {
                    500,
                    502,
                    503,
                    504,
                }

                if (
                    status_code not in errores_transitorios
                    or intento >= max_intentos
                ):
                    raise

                espera = 2 ** intento

                print(
                    "[GEMINI] Error transitorio "
                    f"{status_code} | "
                    f"intento={intento}/{max_intentos} | "
                    f"reintento_en={espera}s"
                )

                time.sleep(espera)

    @staticmethod
    def _parse_json(
        texto: str | None,
        *,
        mensaje_vacio: str,
        mensaje_invalido: str,
    ) -> dict[str, Any]:
        """Parsea JSON sin aceptar contenido semántico inventado.

        Gemini con response_mime_type=application/json normalmente devuelve JSON
        puro, pero algunas respuestas pueden llegar rodeadas por fences o por
        texto técnico residual. Se tolera únicamente ese envoltorio: nunca se
        completa ni repara un JSON truncado.
        """
        if not texto or not texto.strip():
            raise RuntimeError(mensaje_vacio)

        limpio = texto.strip()

        if limpio.startswith("```"):
            lineas = limpio.splitlines()
            if lineas and lineas[0].strip().lower() in {"```", "```json"}:
                lineas = lineas[1:]
            if lineas and lineas[-1].strip() == "```":
                lineas = lineas[:-1]
            limpio = "\n".join(lineas).strip()

        candidatos = [limpio]
        inicio = limpio.find("{")
        fin = limpio.rfind("}")
        if inicio >= 0 and fin > inicio:
            objeto = limpio[inicio : fin + 1]
            if objeto != limpio:
                candidatos.append(objeto)

        ultimo_error: json.JSONDecodeError | None = None
        for candidato in candidatos:
            try:
                salida = json.loads(candidato)
            except json.JSONDecodeError as exc:
                ultimo_error = exc
                continue

            if isinstance(salida, dict):
                return salida

        detalle = ""
        if ultimo_error is not None:
            detalle = (
                f" linea={ultimo_error.lineno}"
                f" columna={ultimo_error.colno}"
                f" pos={ultimo_error.pos}"
                f" longitud={len(limpio)}"
            )

        raise RuntimeError(
            f"{mensaje_invalido}{detalle}"
        ) from ultimo_error

    @staticmethod
    def _diagnosticar_respuesta_json(response: Any, texto: str | None) -> None:
        """Log técnico mínimo, sin imprimir comentarios ni el cuerpo completo."""
        longitud = len(texto or "")
        finish_reason = None
        try:
            candidatos = getattr(response, "candidates", None) or []
            if candidatos:
                finish_reason = getattr(candidatos[0], "finish_reason", None)
        except Exception:
            finish_reason = None

        print(
            "[GEMINI][JSON] "
            f"longitud={longitud} finish_reason={finish_reason}"
        )

    # ============================================================
    # RESOLUCIÓN DE RELACIONES SEMÁNTICAS
    # ============================================================

    def resolver(
        self,
        *,
        categoria: str,
        hallazgos: list[dict[str, Any]],
        evidencias_contexto: (
            dict[str, dict[str, Any]] | None
        ) = None,
        usar_evidencia: bool = False,
    ) -> list[dict[str, Any]]:

        if len(hallazgos) < 2:
            return []

        client = self._crear_cliente()

        entrada = self._preparar_entrada(
            hallazgos=hallazgos,
            evidencias_contexto=(
                evidencias_contexto or {}
            ),
            usar_evidencia=usar_evidencia,
        )

        prompt = self._crear_prompt(
            categoria=categoria,
            entrada=entrada,
            usar_evidencia=usar_evidencia,
        )

        response = client.models.generate_content(
            model=self.modelo,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.0,
                response_mime_type="application/json",
            ),
        )

        respuesta = self._parse_json(
            getattr(response, "text", None),
            mensaje_vacio=(
                "El proveedor semántico no devolvió "
                "respuesta."
            ),
            mensaje_invalido=(
                "La respuesta del proveedor semántico "
                "no es JSON válido."
            ),
        )

        relaciones = respuesta.get(
            "relaciones",
            [],
        )

        if not isinstance(relaciones, list):
            return []

        return relaciones

    def resolver_global(
        self,
        *,
        hallazgos: dict[str, list[dict[str, Any]]],
        evidencias_contexto: dict[str, dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """
        Resuelve todas las categorías y produce la lectura analítica
        general en UNA única llamada al proveedor.

        La lectura es independiente del Marco de análisis. No clasifica
        respuestas al Marco, no calcula cantidades y no redacta el
        informe final.
        """
        client = self._crear_cliente()
        evidencias_contexto = evidencias_contexto or {}

        entrada: dict[str, list[dict[str, Any]]] = {}
        for categoria, items in hallazgos.items():
            preparados: list[dict[str, Any]] = []
            for hallazgo in items:
                item = {
                    "id": hallazgo.get("_hallazgo_id"),
                    "etiqueta": hallazgo.get("etiqueta"),
                    "variantes": hallazgo.get("variantes_etiqueta", []),
                    "descripciones": hallazgo.get("descripciones_observadas", []),
                    "cantidad_evidencias": hallazgo.get("cantidad_evidencias", 0),
                    "evidencias": self._obtener_evidencias_hallazgo(
                        hallazgo=hallazgo,
                        evidencias_contexto=evidencias_contexto,
                    )[:4],
                }
                preparados.append(item)
            entrada[categoria] = preparados

        datos_json = json.dumps(
            entrada,
            ensure_ascii=False,
            separators=(",", ":"),
            default=str,
        )

        prompt = f"""
Sos el consolidador semántico global de DATOS.

Recibís hallazgos ya detectados por categoría y una muestra trazable de
sus evidencias originales. Esta es la ÚNICA pasada global de IA de la
consolidación.

Debés realizar DOS tareas dentro de la MISMA respuesta:

1. RELACIONES SEMÁNTICAS
Para cada categoría, proponer únicamente relaciones justificadas entre
hallazgos de ESA MISMA categoría.

Tipos permitidos:
- EQUIVALENTE: mismo significado; sólo éste puede habilitar fusión.
- ES_SUBCONCEPTO_DE: uno es una forma más específica del otro.
- RELACIONADO_CON: existe relación clara pero son conceptos distintos.

No devuelvas INCIERTO. Ante duda, no propongas relación.
Parecido lingüístico, compartir palabras o coocurrencia no demuestran
equivalencia. Una mención no equivale a apoyo. Apoyo no equivale a una
elección. Rechazo no implica preferencia alternativa. Conservá matices.

2. LECTURA ANALÍTICA GENERAL
Construí una lectura de la conversación INDEPENDIENTE de cualquier Marco
de análisis. Debe preservar inteligencia útil para informes posteriores
sin volver a consultar IA.

La lectura debe explicar qué expresan conjuntamente los contenidos, no
limitarse a contar menciones. Puede identificar argumentos, contrastes,
tensiones y conclusiones sólo cuando estén sustentados por los hallazgos
y evidencias recibidos.

Una frase como "se identificaron 10 evidencias sobre X" NO es una
conclusión analítica. Una conclusión debe explicar una relación o patrón
sustentado por la evidencia.

REGLAS OBLIGATORIAS:
- No inventes IDs ni hechos.
- Usá únicamente IDs presentes en la entrada.
- No alteres cantidades ni calcules porcentajes.
- No extrapoles el corpus a una población.
- No infieras causalidad ni motivaciones no expresadas.
- Acusaciones, rumores o denuncias deben conservarse como expresiones de
  participantes, nunca como hechos comprobados.
- No produzcas recomendaciones, rankings, ganadores, predicciones ni
  evaluaciones de personas.
- En contenido político, mantené lenguaje estrictamente descriptivo y
  neutral.
- Cada conclusión, argumento o tensión debe incluir contenido_ids que la
  sustenten. Si no hay soporte trazable suficiente, omitila.
- La síntesis general debe ser breve: máximo 120 palabras.
- Máximo 5 conclusiones, 5 argumentos, 5 tensiones y 5 advertencias.

Devolvé EXCLUSIVAMENTE JSON válido con esta estructura:
{{
  "relaciones": {{
    "nombre_categoria": [
      {{
        "tipo": "EQUIVALENTE | ES_SUBCONCEPTO_DE | RELACIONADO_CON",
        "ids": ["hallazgo_id_1", "hallazgo_id_2"],
        "etiqueta_canonica": "sólo para EQUIVALENTE",
        "origen_id": "sólo para ES_SUBCONCEPTO_DE",
        "destino_id": "sólo para ES_SUBCONCEPTO_DE",
        "confianza": 0.95
      }}
    ]
  }},
  "lectura_analitica": {{
    "version": "1.0",
    "sintesis_general": "lectura breve de la conversación",
    "conclusiones": [
      {{
        "titulo": "título neutral",
        "conclusion": "lectura analítica",
        "contenido_ids": ["uuid"]
      }}
    ],
    "argumentos": [
      {{
        "tema": "tema",
        "posicion": "descripción neutral de la posición",
        "argumento": "argumento expresado",
        "contenido_ids": ["uuid"]
      }}
    ],
    "tensiones": [
      {{
        "titulo": "tensión observada",
        "descripcion": "contraste sustentado",
        "contenido_ids": ["uuid"]
      }}
    ],
    "advertencias": [
      {{
        "titulo": "advertencia",
        "descripcion": "alcance o limitación",
        "tipo": "METODOLOGICA | EVIDENCIA | INTERPRETACION",
        "contenido_ids": ["uuid"]
      }}
    ]
  }}
}}

HALLAZGOS Y EVIDENCIAS:
{datos_json}
""".strip()

        response = self._generar_con_reintentos(
            client,
            model=self.modelo,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.0,
                response_mime_type="application/json",
            ),
        )

        texto_respuesta = getattr(response, "text", None)
        self._diagnosticar_respuesta_json(response, texto_respuesta)

        salida = self._parse_json(
            texto_respuesta,
            mensaje_vacio=(
                "El proveedor semántico no devolvió consolidación global."
            ),
            mensaje_invalido=(
                "La consolidación global del proveedor no es JSON válido."
            ),
        )

        if "relaciones" not in salida:
            raise RuntimeError(
                "La consolidación global omitió el campo obligatorio "
                "'relaciones'. Se conserva el resultado determinista."
            )

        relaciones = salida["relaciones"]
        if not isinstance(relaciones, dict):
            raise RuntimeError(
                "La consolidación global devolvió 'relaciones' "
                "con un formato inválido: se esperaba un objeto JSON."
            )

        lectura = salida.get("lectura_analitica")
        if not isinstance(lectura, dict):
            lectura = None

        return {
            "relaciones": relaciones,
            "lectura_analitica": lectura,
        }

    # ============================================================
    # PREPARACIÓN DE HALLAZGOS
    # ============================================================

    def _preparar_entrada(
        self,
        *,
        hallazgos: list[dict[str, Any]],
        evidencias_contexto: dict[
            str,
            dict[str, Any],
        ],
        usar_evidencia: bool,
    ) -> list[dict[str, Any]]:

        salida: list[dict[str, Any]] = []

        for hallazgo in hallazgos:

            item: dict[str, Any] = {
                "id": hallazgo["_hallazgo_id"],
                "etiqueta": hallazgo.get(
                    "etiqueta"
                ),
                "variantes": hallazgo.get(
                    "variantes_etiqueta",
                    [],
                ),
                "descripciones": hallazgo.get(
                    "descripciones_observadas",
                    [],
                ),
            }

            if usar_evidencia:
                item["evidencias"] = (
                    self._obtener_evidencias_hallazgo(
                        hallazgo=hallazgo,
                        evidencias_contexto=(
                            evidencias_contexto
                        ),
                    )
                )

            salida.append(item)

        return salida

    @staticmethod
    def _obtener_evidencias_hallazgo(
        *,
        hallazgo: dict[str, Any],
        evidencias_contexto: dict[
            str,
            dict[str, Any],
        ],
    ) -> list[dict[str, Any]]:
        """
        Recupera evidencia asociada al hallazgo.

        Se limita la cantidad enviada al proveedor para
        evitar reenviar innecesariamente grandes partes
        del corpus durante la consolidación V4.
        """

        resultado: list[dict[str, Any]] = []
        ids_vistos: set[str] = set()

        for referencia in hallazgo.get(
            "evidencias",
            [],
        ):

            contenido_id = referencia.get(
                "contenido_id"
            )

            if not contenido_id:
                continue

            contenido_id = str(
                contenido_id
            )

            if contenido_id in ids_vistos:
                continue

            evidencia = evidencias_contexto.get(
                contenido_id
            )

            if not evidencia:
                continue

            ids_vistos.add(
                contenido_id
            )

            resultado.append(
                {
                    "contenido_id": contenido_id,
                    "tipo": evidencia.get(
                        "tipo"
                    ),
                    "texto": evidencia.get(
                        "texto"
                    ),
                    "contenido_padre_id": (
                        evidencia.get(
                            "contenido_padre_id"
                        )
                    ),
                    "actor_fuente_id": (
                        evidencia.get(
                            "actor_fuente_id"
                        )
                    ),
                    "fecha_origen": (
                        evidencia.get(
                            "fecha_origen"
                        )
                    ),
                    "truncado": evidencia.get(
                        "truncado"
                    ),
                    "confianza_extraccion": (
                        evidencia.get(
                            "confianza_extraccion"
                        )
                    ),
                }
            )

            if len(resultado) >= 8:
                break

        return resultado

    # ============================================================
    # PROMPT DE RELACIONES SEMÁNTICAS
    # ============================================================

    @staticmethod
    def _crear_prompt(
        *,
        categoria: str,
        entrada: list[dict[str, Any]],
        usar_evidencia: bool,
    ) -> str:

        datos_json = json.dumps(
            entrada,
            ensure_ascii=False,
            indent=2,
        )

        contexto_evidencia = (
            """
Disponés además de evidencia textual original asociada a
cada hallazgo.

Usala exclusivamente para resolver ambigüedades de identidad
o significado.

La evidencia NO autoriza a realizar un nuevo análisis general
del corpus.

No inventes hechos que no estén expresados en ella.
"""
            if usar_evidencia
            else
            """
En esta primera resolución NO disponés de evidencia textual
original.

Si etiqueta, variantes y descripciones no permiten decidir
con seguridad una posible equivalencia, devolvé INCIERTO.

INCIERTO permitirá que DATOS realice posteriormente una
segunda resolución utilizando evidencia original.
"""
        )

        return f"""
Sos un resolvedor de relaciones semánticas de DATOS.

Trabajás exclusivamente con la categoría:

{categoria}

Tu tarea NO es analizar nuevamente el corpus.

Tu tarea es clasificar relaciones entre hallazgos que ya
fueron detectados.

TIPOS PERMITIDOS:

EQUIVALENTE
Dos hallazgos representan esencialmente la misma entidad,
concepto o significado y pueden sustituirse por un único
hallazgo sin pérdida semántica relevante.

ES_SUBCONCEPTO_DE
Un hallazgo es una forma más específica de otro.
No deben fusionarse.

RELACIONADO_CON
Existe una relación semántica clara, pero siguen siendo
conceptos o entidades distintos.
No deben fusionarse.

INCIERTO
La información disponible no permite establecer con
seguridad cuál de las relaciones anteriores corresponde.
No deben fusionarse.

REGLA FUNDAMENTAL:

Ante duda, INCIERTO.

Sólo EQUIVALENTE podrá autorizar posteriormente una fusión,
y esa decisión final pertenece a DATOS, no a vos.

{contexto_evidencia}

REGLAS GENERALES:

- No inventes IDs.
- Sólo usá IDs presentes en la entrada.
- No compares elementos externos a esta categoría.
- Parecido lingüístico no implica equivalencia.
- Compartir palabras no implica equivalencia.
- Coocurrencia no implica equivalencia.
- No uses cantidades para decidir equivalencia.
- No inventes evidencias.
- No conviertas acusaciones o afirmaciones en hechos.
- No atribuyas motivaciones psicológicas no expresadas.
- No produzcas rankings, ganadores ni predicciones.

REGLAS PARA ENTIDADES:

- Dos personas mencionadas juntas siguen siendo potencialmente
  dos entidades diferentes.
- Diferencias ortográficas menores pueden ser equivalentes.
- Nombre completo y abreviación pueden ser equivalentes sólo
  si la identidad común está suficientemente sustentada.
- Un apodo puede ser equivalente sólo si existe asociación
  suficiente con la misma entidad.
- Compartir apellido no demuestra identidad.
- Un nombre de pila ambiguo no demuestra identidad.
- Expresiones que contienen dos nombres unidos por "y", "/"
  o "&" pueden representar múltiples entidades.

REGLAS CONCEPTUALES:

- Tema general y tema específico suelen ser
  ES_SUBCONCEPTO_DE, no EQUIVALENTE.
- Una mención no equivale a apoyo.
- Apoyo no equivale automáticamente a una elección.
- Rechazo no implica preferencia alternativa.
- Tonos próximos pueden estar relacionados sin ser
  equivalentes.
- Mencionar, apoyar, preferir, promover y elegir son acciones
  conceptualmente distintas.
- Conservá la diferencia entre problema, necesidad, demanda,
  acusación y alegación.
- No elimines matices sólo para reducir hallazgos.

FORMATO:

Devolvé exclusivamente JSON válido:

{{
  "relaciones": [
    {{
      "tipo": "EQUIVALENTE",
      "ids": ["id_1", "id_2"],
      "etiqueta_canonica": "Etiqueta neutral",
      "confianza": 0.95
    }},
    {{
      "tipo": "ES_SUBCONCEPTO_DE",
      "ids": ["id_3", "id_4"],
      "origen_id": "id_3",
      "destino_id": "id_4",
      "confianza": 0.92
    }},
    {{
      "tipo": "RELACIONADO_CON",
      "ids": ["id_5", "id_6"],
      "confianza": 0.90
    }},
    {{
      "tipo": "INCIERTO",
      "ids": ["id_7", "id_8"],
      "confianza": 0.70
    }}
  ]
}}

No agregues explicaciones fuera del JSON.

No es obligatorio relacionar todos los hallazgos.

HALLAZGOS:

{datos_json}
""".strip()

    # ============================================================
    # INTERPRETACIÓN DEL CONTEXTO
    # ============================================================

    def interpretar_contexto(
        self,
        *,
        marco_analisis: str,
    ) -> dict[str, Any]:
        """
        Interpreta exclusivamente la estructura del Marco.

        No recibe evidencias y no analiza el corpus.
        """

        client = self._crear_cliente()

        prompt = f"""
Sos el intérprete de contexto de DATOS.

Tu única tarea es comprender qué información solicita el
CONTEXTO recibido y determinar qué estructura resulta adecuada
para interpretar posteriormente evidencias relacionadas con él.

No estás analizando todavía ninguna evidencia.

No presupongas que el contexto corresponde a:
- una encuesta;
- una elección;
- una preferencia;
- personas;
- productos;
- satisfacción;
- problemas;
- opciones cerradas;
- ninguna otra estructura particular.

La estructura debe surgir exclusivamente del CONTEXTO.

TIPOS DE ESTRUCTURA:

CERRADA:
El contexto contiene categorías, alternativas u opciones
explícitas contra las cuales pueden clasificarse respuestas.

ABIERTA:
El contexto solicita descubrir respuestas, temas, problemas,
necesidades, opiniones u otros elementos que no están definidos
previamente como categorías cerradas.

DIMENSIONAL:
El contexto define dimensiones o aspectos concretos que deben
examinarse y una evidencia puede aportar información sobre uno
o varios de ellos.

OTRA:
La estructura no encaja inequívocamente en las anteriores.

REGLAS:

- No inventes categorías.
- No completes información ausente.
- Conservá las categorías explícitas tal como aparecen en el
  contexto.
- No conviertas automáticamente personas o entidades mencionadas
  en categorías.
- Sólo consideralas categorías cuando el propio contexto las
  presente como alternativas, categorías o dimensiones.
- No produzcas conclusiones sobre evidencias porque todavía no
  recibiste ninguna.
- No produzcas rankings, recomendaciones, ganadores ni
  predicciones.

CONTEXTO:

{marco_analisis}

Respondé exclusivamente JSON válido:

{{
  "foco": "descripción breve y fiel de qué se quiere conocer",
  "estructura": "CERRADA | ABIERTA | DIMENSIONAL | OTRA",
  "categorias": [
    "categoría explícita del contexto"
  ]
}}
""".strip()

        response = self._generar_con_reintentos(
            client,
            model=self.modelo,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.0,
                response_mime_type="application/json",
            ),
        )

        salida = self._parse_json(
            getattr(response, "text", None),
            mensaje_vacio=(
                "El proveedor no devolvió una "
                "interpretación del contexto."
            ),
            mensaje_invalido=(
                "La interpretación del contexto "
                "no es JSON válido."
            ),
        )

        foco = str(
            salida.get("foco") or ""
        ).strip()

        estructura = str(
            salida.get("estructura") or ""
        ).strip().upper()

        estructuras_validas = {
            "CERRADA",
            "ABIERTA",
            "DIMENSIONAL",
            "OTRA",
        }

        if estructura not in estructuras_validas:
            estructura = "OTRA"

        categorias_raw = salida.get(
            "categorias"
        ) or []

        categorias: list[str] = []
        categorias_vistas: set[str] = set()

        if isinstance(categorias_raw, list):
            for categoria in categorias_raw:
                etiqueta = str(
                    categoria or ""
                ).strip()

                if not etiqueta:
                    continue

                clave = etiqueta.casefold()

                if clave in categorias_vistas:
                    continue

                categorias_vistas.add(clave)
                categorias.append(etiqueta)

        # Una estructura cerrada sin categorías explícitas
        # no es utilizable como cerrada.
        if estructura == "CERRADA" and not categorias:
            estructura = "OTRA"

        return {
            "foco": foco,
            "estructura": estructura,
            "categorias": categorias,
        }

    # ============================================================
    # CLASIFICACIÓN CONTEXTUAL POR LOTE
    # ============================================================

    def clasificar_evidencias_contextuales(
        self,
        *,
        contexto_interpretado: dict[str, Any],
        evidencias: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """
        Clasifica un lote de evidencias respecto del contexto.

        Este método NO cuenta, NO calcula proporciones y NO genera
        el informe. Devuelve una clasificación por contenido_id.
        """

        if not evidencias:
            return []

        client = self._crear_cliente()

        evidencias_reducidas: list[
            dict[str, Any]
        ] = []

        for evidencia in evidencias:

            contenido_id = str(
                evidencia.get("contenido_id") or ""
            ).strip()

            if not contenido_id:
                continue

            evidencias_reducidas.append(
                {
                    "contenido_id": contenido_id,
                    "tipo": evidencia.get("tipo"),
                    "texto": evidencia.get("texto"),
                }
            )

        contexto_json = json.dumps(
            contexto_interpretado,
            ensure_ascii=False,
            indent=2,
            default=str,
        )

        evidencias_json = json.dumps(
            evidencias_reducidas,
            ensure_ascii=False,
            indent=2,
            default=str,
        )

        prompt = f"""
Sos el clasificador contextual de evidencias de DATOS.

Recibís:

1. una interpretación previa del CONTEXTO;
2. un lote de EVIDENCIAS originales.

Tu única tarea es determinar, para CADA evidencia, si aporta
una respuesta al foco solicitado por el contexto.

No hagas una síntesis general.
No redactes un informe.
No calcules cantidades.
No calcules porcentajes.
No determines qué categoría es más importante.
No produzcas rankings.

CONTEXTO INTERPRETADO:

{contexto_json}

ESTADOS POSIBLES:

1. RESPONDE

La evidencia aporta una respuesta interpretable a lo solicitado
por el contexto.

Una respuesta puede ser explícita o contextual.

Su significado como respuesta puede surgir de la relación entre
el contenido observado y el contexto completo, aunque el contenido
aislado sea breve o incompleto.

Si la estructura del contexto contiene categorías explícitas y la
evidencia responde inequívocamente mediante una de ellas, utilizá
exactamente esa categoría.

No exijas palabras, verbos ni fórmulas particulares para considerar
que una evidencia responde.

2. RESPONDE_PERO_NO_CLASIFICABLE

La evidencia responde al foco, pero no puede asignarse
inequívocamente a una única categoría cuando el contexto requiere
esa clasificación.

Puede ocurrir, entre otros casos, cuando la evidencia:
- expresa más de una alternativa sin elegir una;
- rechaza todas las alternativas;
- aporta una alternativa externa;
- resulta ambigua respecto de la clasificación requerida.

Estos son ejemplos conceptuales y no reglas específicas de un
dominio.

3. NO_RESPONDE

La evidencia no aporta una respuesta directa a lo solicitado
por el contexto.

Puede mencionar entidades, categorías, dimensiones o conceptos
relacionados con el contexto sin constituir una respuesta.

Una crítica, comparación, relato, referencia a terceros o discusión
general no constituye automáticamente una respuesta.

REGLAS DE COBERTURA:

- Procesá TODAS las evidencias recibidas.
- Cada contenido_id recibido debe aparecer EXACTAMENTE UNA VEZ
  en la salida.
- No inventes contenido_id.
- No omitas contenido_id.
- No dupliques contenido_id.

REGLAS DE CATEGORÍA:

- No inventes categorías.
- Si la estructura es CERRADA, "categoria" sólo puede ser una
  de las categorías recibidas en CONTEXTO INTERPRETADO.
- Conservá exactamente la etiqueta recibida.
- Si no existe una categoría inequívoca, categoria debe ser null.
- Si estado es NO_RESPONDE, categoria debe ser null.
- Si estado es RESPONDE_PERO_NO_CLASIFICABLE,
  categoria debe ser null.
- Si la estructura no requiere categorías cerradas, no fuerces
  una categoría artificial.

REGLAS GENERALES:

- Trabajá exclusivamente con la información recibida.
- Una mera mención no equivale automáticamente a una respuesta.
- Interpretá siempre la evidencia en relación con el contexto.
- No inventes hechos.
- No conviertas acusaciones o rumores en hechos.
- No atribuyas motivaciones no expresadas.
- No extrapoles estas evidencias a una población.
- No produzcas rankings, ganadores, recomendaciones ni
  predicciones.

EVIDENCIAS:

{evidencias_json}

Respondé exclusivamente JSON válido:

{{
  "clasificaciones": [
    {{
      "contenido_id": "uuid original",
      "estado": "RESPONDE | RESPONDE_PERO_NO_CLASIFICABLE | NO_RESPONDE",
      "categoria": "categoría exacta o null"
    }}
  ]
}}
""".strip()

        response = self._generar_con_reintentos(
            client,
            model=self.modelo,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.0,
                response_mime_type="application/json",
            ),
        )

        texto_respuesta = getattr(
            response,
            "text",
            None,
        )

        if not texto_respuesta:
            raise RuntimeError(
                "El proveedor no devolvió clasificaciones "
                "contextuales."
            )

        try:
            salida = json.loads(
                texto_respuesta
            )

        except json.JSONDecodeError as exc:

            print(
                "\n"
                "========================================\n"
                "ERROR JSON CLASIFICACION CONTEXTUAL\n"
                "========================================"
            )

            print(
                f"ERROR JSON: {exc}"
            )

            print(
                "LONGITUD RESPUESTA:",
                len(texto_respuesta),
            )

            print(
                "INICIO RESPUESTA GEMINI:\n",
                repr(
                    texto_respuesta[:3000]
                ),
            )

            print(
                "FINAL RESPUESTA GEMINI:\n",
                repr(
                    texto_respuesta[-3000:]
                ),
            )

            print(
                "========================================\n"
            )

            raise RuntimeError(
                "La clasificación contextual devuelta "
                "no es JSON válido."
            ) from exc

        # Gemini puede devolver legítimamente:
        #
        # 1) {"clasificaciones": [...]}
        # 2) [...]
        #
        # Normalizamos ambas formas al mismo contrato interno.

        if isinstance(salida, list):
            clasificaciones = salida

        elif isinstance(salida, dict):
            clasificaciones = salida.get(
                "clasificaciones",
                [],
            )

        else:
            raise RuntimeError(
                "La clasificación contextual devuelta "
                "no posee una estructura JSON válida."
            )

        if not isinstance(
            clasificaciones,
            list,
        ):
            raise RuntimeError(
                "La clasificación contextual no contiene "
                "una lista válida de clasificaciones."
            )

        return clasificaciones

    # ============================================================
    # PRESENTACIÓN LEGACY
    # ============================================================

    def interpretar_presentacion(
        self,
        *,
        marco_analisis: str | None,
        resultado_semantico: dict[str, Any],
        evidencias: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Método legacy de presentación.

        Se conserva temporalmente para no romper llamadas existentes.

        La nueva prueba contextual debe utilizar:
        1. interpretar_contexto()
        2. clasificar_evidencias_contextuales()

        Este método podrá retirarse cuando la nueva arquitectura
        quede validada.
        """

        client = self._crear_cliente()

        evidencias_reducidas: list[
            dict[str, Any]
        ] = []

        for evidencia in evidencias:
            evidencias_reducidas.append(
                {
                    "contenido_id": str(
                        evidencia.get(
                            "contenido_id"
                        )
                    ),
                    "tipo": evidencia.get(
                        "tipo"
                    ),
                    "texto": evidencia.get(
                        "texto"
                    ),
                }
            )

        entrada = {
            "marco_analisis": marco_analisis,
            "resultado_semantico": (
                resultado_semantico
            ),
            "evidencias": evidencias_reducidas,
        }

        datos_json = json.dumps(
            entrada,
            ensure_ascii=False,
            indent=2,
            default=str,
        )

        prompt = f"""
Sos la capa de presentación complementaria de DATOS.

Este método se conserva temporalmente para compatibilidad.

Recibís:

1. un Marco de análisis;
2. un análisis semántico ya realizado;
3. las evidencias originales asociadas.

Tu tarea en este método es EXCLUSIVAMENTE preparar información
complementaria para presentación humana.

NO construyas nuevamente el resultado principal del Marco.
NO calcules una distribución de opciones.
NO generes conteos competitivos con el resultado contextual.
NO determines ganadores ni rankings.

El resultado principal del Marco se calcula por otra capa de DATOS.

Usá el análisis semántico y las evidencias para producir:

- una síntesis breve de la captura;
- entre 3 y 5 conceptos consolidados para "qué está pasando";
- expresiones o posturas observadas que aporten comprensión
  complementaria;
- entre 3 y 5 temas emergentes o sensibles para
  "temas que requieren atención".

Evitá duplicar como "expresiones" aquello que ya constituya
simplemente una respuesta al Marco cuando pueda identificarse
claramente como tal.

No inventes contenido_id.
No inventes hechos.
No conviertas acusaciones o rumores en hechos.
No atribuyas motivaciones no expresadas.
No extrapoles el corpus a una población.
No produzcas rankings, ganadores, recomendaciones ni predicciones.

Devolvé exclusivamente JSON válido:

{{
  "sintesis": "texto breve",
  "temas_principales": [
    {{
      "etiqueta": "concepto consolidado",
      "descripcion": "explicación breve",
      "hallazgos_originales": ["etiqueta original"],
      "contenido_ids": ["uuid"]
    }}
  ],
  "expresiones": [
    {{
      "etiqueta": "concepto complementario",
      "descripcion": "explicación breve",
      "hallazgos_originales": ["etiqueta original"],
      "contenido_ids": ["uuid"]
    }}
  ],
  "temas_atencion": [
    {{
      "etiqueta": "concepto",
      "descripcion": "explicación breve",
      "hallazgos_originales": ["etiqueta original"],
      "contenido_ids": ["uuid"]
    }}
  ]
}}

No agregues texto fuera del JSON.

DATOS:

{datos_json}
""".strip()

        response = client.models.generate_content(
            model=self.modelo,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.0,
                response_mime_type="application/json",
            ),
        )

        return self._parse_json(
            getattr(response, "text", None),
            mensaje_vacio=(
                "El proveedor no devolvió una "
                "presentación."
            ),
            mensaje_invalido=(
                "La presentación devuelta no es "
                "JSON válido."
            ),
        )