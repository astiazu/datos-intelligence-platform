# app\services\conocimiento_proyecto_service.py

from __future__ import annotations

import unicodedata
from collections import defaultdict
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.services.cronologia_proyecto_service import (
    CronologiaProyectoService,
)
from app.services.semantic.gemini_relation_provider import (
    GeminiRelationProvider,
)
from app.services.semantic.relation_provider import (
    SemanticRelationProvider,
)


class ConocimientoProyectoService:
    """
    Construye una proyección transversal del conocimiento
    disponible en un Proyecto.

    Responsabilidades:
    - leer resultados semánticos ya persistidos;
    - reunir hallazgos de distintos cortes;
    - homologar equivalencias entre cortes;
    - conservar variantes y trazabilidad temporal;
    - deduplicar evidencias por contenido_id.

    No modifica resultados semánticos históricos.
    No reanaliza contenidos.
    No persiste conocimiento.
    No calcula todavía la lectura evolutiva final.

    Principio:
        La IA interpreta equivalencias.
        DATOS valida, fusiona, deduplica y cuenta.
    """

    CATEGORIAS = (
        "temas",
        "entidades",
        "posturas_expresadas",
        "tonos_sentimientos",
        "intenciones_comunicativas",
        "problemas_necesidades_demandas",
        "patrones_emergentes",
    )

    def __init__(
        self,
        relation_provider: (
            SemanticRelationProvider | None
        ) = None,
    ) -> None:
        self.relation_provider = (
            relation_provider
            if relation_provider is not None
            else GeminiRelationProvider()
        )

    # ==========================================================
    # NORMALIZACIÓN
    # ==========================================================

    @staticmethod
    def _normalizar(texto: str) -> str:
        texto = unicodedata.normalize(
            "NFKD",
            texto,
        )

        texto = "".join(
            caracter
            for caracter in texto
            if not unicodedata.combining(caracter)
        )

        return " ".join(
            texto.lower().strip().split()
        )

    # ==========================================================
    # LECTURA DE RESULTADOS
    # ==========================================================

    @classmethod
    def _obtener_hallazgos(
        cls,
        resultado: dict[str, Any] | None,
    ) -> dict[str, list[dict[str, Any]]]:

        if not isinstance(resultado, dict):
            return {}

        hallazgos = resultado.get("hallazgos")

        if not isinstance(hallazgos, dict):
            hallazgos = resultado.get(
                "hallazgos_universales"
            )

        if not isinstance(hallazgos, dict):
            return {}

        return hallazgos

    @staticmethod
    def _extraer_contenido_ids(
        hallazgo: dict[str, Any],
    ) -> set[str]:

        evidencias = hallazgo.get(
            "evidencias",
            [],
        )

        if not isinstance(evidencias, list):
            return set()

        return {
            str(evidencia["contenido_id"])
            for evidencia in evidencias
            if isinstance(evidencia, dict)
            and evidencia.get("contenido_id")
        }

    # ==========================================================
    # HALLAZGOS TRANSVERSALES
    # ==========================================================

    def _preparar_hallazgos(
        self,
        lectura: dict[str, Any],
    ) -> dict[str, list[dict[str, Any]]]:

        salida: dict[
            str,
            list[dict[str, Any]],
        ] = {
            categoria: []
            for categoria in self.CATEGORIAS
        }

        contador = 0

        for corte in lectura.get("cortes", []):

            if corte.get("tipo") != "INGESTA_ESCUCHA":
                continue

            etiqueta_corte = str(
                corte.get("etiqueta") or ""
            )

            resultado = corte.get(
                "resultado_semantico"
            )

            hallazgos = self._obtener_hallazgos(
                resultado
            )

            for categoria in self.CATEGORIAS:

                items = hallazgos.get(
                    categoria,
                    [],
                )

                if not isinstance(items, list):
                    continue

                for item in items:

                    if not isinstance(item, dict):
                        continue

                    etiqueta = str(
                        item.get("etiqueta") or ""
                    ).strip()

                    if not etiqueta:
                        continue

                    contador += 1

                    variantes = item.get(
                        "variantes_etiqueta",
                        [],
                    )

                    if not isinstance(
                        variantes,
                        list,
                    ):
                        variantes = []

                    contenido_ids = (
                        self._extraer_contenido_ids(
                            item
                        )
                    )

                    salida[categoria].append(
                        {
                            "_hallazgo_id": (
                                f"cp_{contador}"
                            ),
                            "etiqueta": etiqueta,
                            "variantes_etiqueta": (
                                variantes
                            ),
                            "descripciones_observadas": [
                                str(
                                    item.get(
                                        "descripcion"
                                    )
                                    or ""
                                ).strip()
                            ],
                            "cantidad_evidencias": (
                                len(contenido_ids)
                                or int(
                                    item.get(
                                        "cantidad_evidencias"
                                    )
                                    or item.get(
                                        "frecuencia"
                                    )
                                    or 0
                                )
                            ),
                            "_corte": etiqueta_corte,
                            "_contenido_ids": (
                                contenido_ids
                            ),
                        }
                    )

        return salida

    # ==========================================================
    # NORMALIZACIÓN DETERMINISTA TRANSVERSAL
    # ==========================================================

    def _agrupar_identicos(
        self,
        hallazgos: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:

        grupos: dict[
            str,
            list[dict[str, Any]],
        ] = defaultdict(list)

        for hallazgo in hallazgos:
            clave = self._normalizar(
                hallazgo["etiqueta"]
            )

            grupos[clave].append(
                hallazgo
            )

        salida: list[dict[str, Any]] = []

        for miembros in grupos.values():

            primero = miembros[0]

            variantes: set[str] = set()
            observaciones: list[
                dict[str, Any]
            ] = []

            contenido_ids: set[str] = set()

            for miembro in miembros:

                variantes.add(
                    miembro["etiqueta"]
                )

                variantes.update(
                    str(variante)
                    for variante
                    in miembro.get(
                        "variantes_etiqueta",
                        [],
                    )
                    if variante
                )

                ids = set(
                    miembro.get(
                        "_contenido_ids",
                        set(),
                    )
                )

                contenido_ids.update(ids)

                observaciones.append(
                    {
                        "corte": miembro[
                            "_corte"
                        ],
                        "etiqueta_observada": (
                            miembro["etiqueta"]
                        ),
                        "contenido_ids": sorted(
                            ids
                        ),
                    }
                )

            salida.append(
                {
                    "_hallazgo_id": primero[
                        "_hallazgo_id"
                    ],
                    "etiqueta": primero[
                        "etiqueta"
                    ],
                    "variantes_etiqueta": sorted(
                        variantes
                    ),
                    "descripciones_observadas": (
                        [
                            descripcion
                            for miembro in miembros
                            for descripcion
                            in miembro.get(
                                "descripciones_observadas",
                                [],
                            )
                            if descripcion
                        ]
                    ),
                    "cantidad_evidencias": len(
                        contenido_ids
                    ),
                    "_observaciones": (
                        observaciones
                    ),
                }
            )

        return salida

    # ==========================================================
    # EQUIVALENCIAS DETERMINÍSTICAS
    # ==========================================================

    @classmethod
    def _equivalencias_deterministas(
        cls,
        hallazgos: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """
        Construye equivalencias transversales sin IA.

        Dos hallazgos pueden pertenecer al mismo concepto
        únicamente cuando comparten de forma explícita alguna
        etiqueta o variante normalizada.

        No infiere relaciones semánticas.
        No usa conocimiento externo.
        No contiene reglas específicas por Proyecto.
        """

        if len(hallazgos) < 2:
            return []

        por_id = {
            str(item["_hallazgo_id"]): item
            for item in hallazgos
        }

        ids_validos = set(por_id)

        padres: dict[str, str] = {
            item_id: item_id
            for item_id in ids_validos
        }

        def buscar(item_id: str) -> str:
            while padres[item_id] != item_id:
                padres[item_id] = padres[
                    padres[item_id]
                ]
                item_id = padres[item_id]

            return item_id

        def unir(a: str, b: str) -> None:
            raiz_a = buscar(a)
            raiz_b = buscar(b)

            if raiz_a != raiz_b:
                padres[raiz_b] = raiz_a

        claves_por_id: dict[str, set[str]] = {}

        for item_id, hallazgo in por_id.items():
            etiquetas = {
                str(hallazgo.get("etiqueta") or "").strip()
            }

            etiquetas.update(
                str(variante).strip()
                for variante in hallazgo.get(
                    "variantes_etiqueta",
                    [],
                )
                if variante
            )

            claves_por_id[item_id] = {
                cls._normalizar(etiqueta)
                for etiqueta in etiquetas
                if etiqueta
            }

        indice_claves: dict[str, list[str]] = defaultdict(
            list
        )

        for item_id, claves in claves_por_id.items():
            for clave in claves:
                if clave:
                    indice_claves[clave].append(item_id)

        for ids in indice_claves.values():
            if len(ids) < 2:
                continue

            primero = ids[0]

            for item_id in ids[1:]:
                unir(primero, item_id)

        componentes: dict[str, set[str]] = defaultdict(
            set
        )

        for item_id in ids_validos:
            componentes[buscar(item_id)].add(item_id)

        equivalencias: list[dict[str, Any]] = []

        for miembros in componentes.values():
            if len(miembros) < 2:
                continue

            miembros_ordenados = sorted(miembros)

            candidatos: list[str] = []

            for item_id in miembros_ordenados:
                hallazgo = por_id[item_id]

                etiqueta = str(
                    hallazgo.get("etiqueta") or ""
                ).strip()

                if etiqueta:
                    candidatos.append(etiqueta)

            if not candidatos:
                continue

            # Selección determinística de etiqueta canónica:
            # primero la más frecuente por forma normalizada;
            # ante empate, la más corta;
            # finalmente orden lexical.
            frecuencia: dict[str, int] = defaultdict(int)
            representacion: dict[str, str] = {}

            for etiqueta in candidatos:
                clave = cls._normalizar(etiqueta)

                if not clave:
                    continue

                frecuencia[clave] += 1

                actual = representacion.get(clave)

                if (
                    actual is None
                    or len(etiqueta) < len(actual)
                    or (
                        len(etiqueta) == len(actual)
                        and etiqueta.lower()
                        < actual.lower()
                    )
                ):
                    representacion[clave] = etiqueta

            if not frecuencia:
                continue

            clave_canonica = sorted(
                frecuencia,
                key=lambda clave: (
                    -frecuencia[clave],
                    len(representacion[clave]),
                    representacion[clave].lower(),
                ),
            )[0]

            equivalencias.append(
                {
                    "tipo": "EQUIVALENTE",
                    "ids": miembros_ordenados,
                    "etiqueta_canonica": (
                        representacion[clave_canonica]
                    ),
                    "confianza": 1.0,
                    "origen": "DETERMINISTICO",
                }
            )

        equivalencias.sort(
            key=lambda item: (
                item["etiqueta_canonica"].lower(),
                item["ids"],
            )
        )

        return equivalencias
    
    # ==========================================================
    # VALIDACIÓN DE RELACIONES
    # ==========================================================

    @classmethod
    def _equivalencias_validas(
        cls,
        relaciones: list[dict[str, Any]],
        ids_validos: set[str],
    ) -> list[dict[str, Any]]:

        relaciones_validas: list[dict[str, Any]] = []

        for relacion in relaciones:

            if relacion.get("tipo") != "EQUIVALENTE":
                continue

            try:
                confianza = float(
                    relacion.get("confianza", 0) or 0
                )
            except (TypeError, ValueError):
                confianza = 0.0

            if confianza < 0.85:
                continue

            ids = [
                str(item)
                for item in relacion.get("ids", [])
                if str(item) in ids_validos
            ]

            ids = list(dict.fromkeys(ids))

            if len(ids) < 2:
                continue

            etiqueta = str(
                relacion.get(
                    "etiqueta_canonica",
                    ""
                )
            ).strip()

            if not etiqueta:
                continue

            relaciones_validas.append(
                {
                    "tipo": "EQUIVALENTE",
                    "ids": ids,
                    "etiqueta_canonica": etiqueta,
                    "confianza": confianza,
                }
            )

        if not relaciones_validas:
            return []

        padres: dict[str, str] = {
            item: item
            for item in ids_validos
        }

        def buscar(item: str) -> str:
            while padres[item] != item:
                padres[item] = padres[
                    padres[item]
                ]
                item = padres[item]

            return item

        def unir(a: str, b: str) -> None:
            raiz_a = buscar(a)
            raiz_b = buscar(b)

            if raiz_a != raiz_b:
                padres[raiz_b] = raiz_a

        for relacion in relaciones_validas:
            ids = relacion["ids"]

            primero = ids[0]

            for item in ids[1:]:
                unir(primero, item)

        componentes: dict[
            str,
            set[str],
        ] = defaultdict(set)

        for item in ids_validos:
            componentes[buscar(item)].add(item)

        salida: list[dict[str, Any]] = []

        for miembros in componentes.values():

            if len(miembros) < 2:
                continue

            relaciones_componente = [
                relacion
                for relacion in relaciones_validas
                if any(
                    item in miembros
                    for item in relacion["ids"]
                )
            ]

            relaciones_componente.sort(
                key=lambda item: (
                    float(item["confianza"]),
                    len(item["ids"]),
                ),
                reverse=True,
            )

            mejor = relaciones_componente[0]

            etiquetas = [
                str(
                    relacion[
                        "etiqueta_canonica"
                    ]
                ).strip()
                for relacion
                in relaciones_componente
                if relacion.get(
                    "etiqueta_canonica"
                )
            ]

            etiqueta_por_clave: dict[
                str,
                str,
            ] = {}

            for etiqueta in etiquetas:
                clave = cls._normalizar(
                    etiqueta
                )

                etiqueta_por_clave.setdefault(
                    clave,
                    etiqueta,
                )

            clave_mejor = cls._normalizar(
                mejor["etiqueta_canonica"]
            )

            etiqueta_canonica = (
                etiqueta_por_clave.get(
                    clave_mejor,
                    mejor["etiqueta_canonica"],
                )
            )

            salida.append(
                {
                    "tipo": "EQUIVALENTE",
                    "ids": sorted(miembros),
                    "etiqueta_canonica": (
                        etiqueta_canonica
                    ),
                    "confianza": max(
                        float(
                            relacion["confianza"]
                        )
                        for relacion
                        in relaciones_componente
                    ),
                }
            )

        salida.sort(
            key=lambda item: (
                -float(item["confianza"]),
                item["etiqueta_canonica"],
            )
        )

        return salida
    # ==========================================================
    # FUSIÓN TRANSVERSAL
    # ==========================================================

    @staticmethod
    def _fusionar_equivalencias(
        hallazgos: list[dict[str, Any]],
        equivalencias: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:

        por_id = {
            item["_hallazgo_id"]: item
            for item in hallazgos
        }

        fusionados: set[str] = set()

        salida: list[dict[str, Any]] = []

        for equivalencia in equivalencias:

            ids = equivalencia["ids"]

            miembros = [
                por_id[item]
                for item in ids
                if item in por_id
            ]

            if len(miembros) < 2:
                continue

            variantes: set[str] = set()

            observaciones: list[
                dict[str, Any]
            ] = []

            for miembro in miembros:

                variantes.add(
                    miembro["etiqueta"]
                )

                variantes.update(
                    miembro.get(
                        "variantes_etiqueta",
                        [],
                    )
                )

                observaciones.extend(
                    miembro.get(
                        "_observaciones",
                        [],
                    )
                )

            salida.append(
                {
                    "categoria": None,
                    "concepto_id": (
                        min(ids)
                    ),
                    "etiqueta": equivalencia[
                        "etiqueta_canonica"
                    ],
                    "variantes": sorted(
                        variantes
                    ),
                    "observaciones": (
                        observaciones
                    ),
                    "confianza_equivalencia": (
                        equivalencia[
                            "confianza"
                        ]
                    ),
                }
            )

            fusionados.update(ids)

        for hallazgo in hallazgos:

            if (
                hallazgo["_hallazgo_id"]
                in fusionados
            ):
                continue

            salida.append(
                {
                    "categoria": None,
                    "concepto_id": hallazgo[
                        "_hallazgo_id"
                    ],
                    "etiqueta": hallazgo[
                        "etiqueta"
                    ],
                    "variantes": hallazgo.get(
                        "variantes_etiqueta",
                        [],
                    ),
                    "observaciones": (
                        hallazgo.get(
                            "_observaciones",
                            [],
                        )
                    ),
                    "confianza_equivalencia": (
                        None
                    ),
                }
            )

        return salida

    # ==========================================================
    # API PÚBLICA
    # ==========================================================

    def construir(
        self,
        db: Session,
        proyecto_id: UUID,
        *,
        usar_resolucion_semantica: bool = True,
    ) -> dict[str, Any]:

        lectura = (
            CronologiaProyectoService()
            .preparar_lectura_evolutiva(
                db,
                proyecto_id,
            )
        )

        preparados = (
            self._preparar_hallazgos(
                lectura
            )
        )

        conocimiento: dict[
            str,
            list[dict[str, Any]],
        ] = {}

        relaciones_salida: dict[
            str,
            list[dict[str, Any]],
        ] = {}

        for categoria in self.CATEGORIAS:

            hallazgos = (
                self._agrupar_identicos(
                    preparados[categoria]
                )
            )

            ids_validos = {
                item["_hallazgo_id"]
                for item in hallazgos
            }

            if (
                usar_resolucion_semantica
                and len(hallazgos) >= 2
            ):
                relaciones = (
                    self.relation_provider.resolver(
                        categoria=categoria,
                        hallazgos=hallazgos,
                        evidencias_contexto=None,
                        usar_evidencia=False,
                    )
                )

                equivalencias = (
                    self._equivalencias_validas(
                        relaciones,
                        ids_validos,
                    )
                )

            else:
                relaciones = []

                equivalencias = (
                    self._equivalencias_deterministas(
                        hallazgos
                    )
                )

            conceptos = (
                self._fusionar_equivalencias(
                    hallazgos,
                    equivalencias,
                )
            )

            for concepto in conceptos:
                concepto[
                    "categoria"
                ] = categoria

            conocimiento[categoria] = (
                conceptos
            )

            relaciones_salida[
                categoria
            ] = equivalencias

        return {
            "proyecto_id": lectura[
                "proyecto_id"
            ],
            "proyecto_nombre": lectura[
                "proyecto_nombre"
            ],
            "marco_analisis": lectura.get(
                "marco_analisis"
            ),
            "cantidad_cortes": len(
                lectura.get(
                    "cortes",
                    []
                )
            ),
            "conocimiento": conocimiento,
            "relaciones_equivalentes": (
                relaciones_salida
            ),
            "metadata": {
                "tipo": (
                    "PROYECCION_CONOCIMIENTO_PROYECTO"
                ),
                "persistido": False,
                "reanaliza_contenidos": False,
                "resolucion": (
                    "SEMANTICA"
                    if usar_resolucion_semantica
                    else "DETERMINISTICA"
                ),
                "usa_ia": usar_resolucion_semantica,
                "provider": (
                    self.relation_provider.nombre
                    if usar_resolucion_semantica
                    else None
                ),
                "provider_version": (
                    self.relation_provider.version
                    if usar_resolucion_semantica
                    else None
                ),
            },
        }