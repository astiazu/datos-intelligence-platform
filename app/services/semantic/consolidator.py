# app\services\semantic\consolidator.py
from __future__ import annotations

import re
import unicodedata
from typing import Any

from app.services.semantic.gemini_relation_provider import GeminiRelationProvider
from app.services.semantic.relation_provider import SemanticRelationProvider


CATEGORIAS = (
    "temas",
    "entidades",
    "posturas_expresadas",
    "tonos_sentimientos",
    "intenciones_comunicativas",
    "problemas_necesidades_demandas",
    "patrones_emergentes",
)

TIPOS_RELACION = (
    "EQUIVALENTE",
    "ES_SUBCONCEPTO_DE",
    "RELACIONADO_CON",
    "INCIERTO",
)


class SemanticConsolidator:
    """
    Consolidador semántico final de DATOS.

    Flujo:

        resultados parciales
                ↓
        normalización determinista
                ↓
        resolución semántica
                ↓
        EQUIVALENTE ───────────→ fusionar
        ES_SUBCONCEPTO_DE ─────→ conservar relación
        RELACIONADO_CON ───────→ conservar relación
                ↓
        deduplicación por contenido_id
                ↓
        recálculo determinista
                ↓
        resultado final

    Principio:

        La IA interpreta relaciones.
        DATOS decide qué se fusiona.
        DATOS cuenta.

    Sólo EQUIVALENTE permite fusionar hallazgos.

    Ante duda:
        NO fusionar.
    """

    def __init__(
        self,
        modelo: str = "gemini-3.5-flash-lite",
        relation_provider: SemanticRelationProvider | None = None,
    ) -> None:
        self.modelo = modelo
        self.relation_provider = (
            relation_provider
            if relation_provider is not None
            else GeminiRelationProvider(modelo=modelo)
        )

    # ============================================================
    # API PÚBLICA
    # ============================================================

    def consolidar(
        self,
        datos: dict[str, Any],
    ) -> dict[str, Any]:

        total_contenidos = int(
            datos.get("total_contenidos") or 0
        )

        salida: dict[str, Any] = {
            "ingesta_id": datos["ingesta_id"],
            "fecha_captura": datos.get("fecha_captura"),
            "total_contenidos": total_contenidos,
            "total_lotes": datos.get("total_lotes", 0),
            "metodo_consolidacion": (
                "SEMANTICA_RELACIONAL_GLOBAL_V5"
            ),
            "hallazgos": {},
            "relaciones_semanticas": {
                categoria: []
                for categoria in CATEGORIAS
            },
        }

        # --------------------------------------------------------
        # ETAPA 1
        # Consolidación determinista inicial.
        # --------------------------------------------------------

        for categoria in CATEGORIAS:
            salida["hallazgos"][categoria] = (
                self._consolidar_categoria_inicial(
                    datos=datos,
                    categoria=categoria,
                    total_contenidos=total_contenidos,
                )
            )

        # P4.8.7: dimensiones contextuales por fuera de las categorías
        # universales. No participan de equivalencias entre destinatarios.
        dimensiones = self._consolidar_dimensiones_contextuales(datos)
        if dimensiones:
            salida["dimensiones_contextuales"] = dimensiones

        if not self._hay_candidatos_semanticos(
            salida["hallazgos"]
        ):
            return salida

        # --------------------------------------------------------
        # ETAPA 2
        # Resolución semántica.
        #
        # Gemini clasifica relaciones.
        # NO calcula cantidades.
        # NO modifica evidencias.
        # --------------------------------------------------------

        try:
            resolucion_global = (
                self._detectar_relaciones_semanticas(
                    hallazgos=salida["hallazgos"],
                    evidencias_contexto=datos.get(
                        "evidencias_contexto",
                        {},
                    ),
                )
            )
            propuesta = resolucion_global["relaciones"]
            lectura_analitica = resolucion_global.get(
                "lectura_analitica"
            )
            salida["auditoria_consolidacion"] = resolucion_global.get(
                "auditoria_consolidacion",
                {},
            )
        except Exception as exc:
            # El fallo de la capa avanzada nunca destruye
            # el resultado determinista válido.

            salida["metodo_consolidacion"] = (
                "NORMALIZACION_DETERMINISTA_V1"
            )

            salida["advertencia_consolidacion"] = (
                "No fue posible completar la "
                "consolidación semántica relacional. "
                "Se conserva la consolidación "
                "determinista."
            )

            salida[
                "error_consolidacion_semantica"
            ] = str(exc)

            return salida

        # --------------------------------------------------------
        # ETAPA 3
        # Sólo las equivalencias se fusionan.
        #
        # Jerarquías y relaciones se preservan.
        # --------------------------------------------------------

        hallazgos_finales: dict[
            str,
            list[dict[str, Any]],
        ] = {}

        for categoria in CATEGORIAS:

            originales = salida[
                "hallazgos"
            ].get(
                categoria,
                [],
            )

            relaciones_categoria = propuesta.get(
                categoria,
                [],
            )

            equivalencias = [
                relacion
                for relacion in relaciones_categoria
                if relacion.get("tipo")
                == "EQUIVALENTE"
            ]

            otras_relaciones = [
                relacion
                for relacion in relaciones_categoria
                if relacion.get("tipo")
                in (
                    "ES_SUBCONCEPTO_DE",
                    "RELACIONADO_CON",
                )
            ]

            hallazgos_finales[categoria] = (
                self._aplicar_equivalencias(
                    categoria=categoria,
                    hallazgos=originales,
                    relaciones_equivalentes=(
                        equivalencias
                    ),
                    total_contenidos=(
                        total_contenidos
                    ),
                )
            )

            salida[
                "relaciones_semanticas"
            ][categoria] = otras_relaciones

        salida["hallazgos"] = hallazgos_finales
        auditoria = salida.get("auditoria_consolidacion", {})
        categorias_auditoria = auditoria.get("categorias", {})

        for categoria in CATEGORIAS:
            hallazgos_categoria = hallazgos_finales.get(categoria, [])

            fusiones = [
                hallazgo
                for hallazgo in hallazgos_categoria
                if hallazgo.get("consolidacion_semantica") is True
            ]

            detalle = categorias_auditoria.setdefault(categoria, {})
            detalle["fusiones_efectivas"] = len(fusiones)
            detalle["hallazgos_originales_fusionados"] = sum(
                len(hallazgo.get("hallazgos_origen_ids", []))
                for hallazgo in fusiones
            )
        if lectura_analitica:
            salida["lectura_analitica"] = lectura_analitica

        return salida

    def _consolidar_dimensiones_contextuales(
        self,
        datos: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Conserva dimensiones del Marco con evidencias verificadas.

        No fusiona destinatarios distintos ni calcula proporciones sobre
        universos cuya cobertura no esté demostrada.
        """
        dimensiones: dict[str, dict[str, Any]] = {}
        for lote in datos.get("lotes", []):
            resultado = lote.get("resultado") or {}
            contexto = resultado.get("hallazgos_contextuales") or {}
            ids_lote = {str(i) for i in lote.get("contenido_ids", [])}
            for dimension in contexto.get("dimensiones_contextuales", []):
                nombre = str(dimension.get("nombre") or "").strip()
                if not nombre:
                    continue
                # Mantener la denominación original del Marco.
                clave_dimension = self._normalizar(nombre)
                if not clave_dimension:
                    continue
                destino = dimensiones.setdefault(clave_dimension, {
                    "nombre": nombre,
                    "descripcion": dimension.get("descripcion"),
                    "origen": dimension.get("origen", "MODELO_SEMANTICO"),
                    "hallazgos": {},
                })
                for hallazgo in dimension.get("hallazgos", []):
                    etiqueta = str(hallazgo.get("etiqueta") or "").strip()
                    if not etiqueta:
                        continue
                    # La etiqueta incluye destinatario y valoración.
                    # Nunca fusionar etiquetas diferentes por similitud LLM.
                    clave = self._normalizar(etiqueta)
                    grupo = destino["hallazgos"].setdefault(clave, {
                        "etiqueta": etiqueta,
                        "descripciones_observadas": [],
                        "evidencias": {},
                    })
                    descripcion = hallazgo.get("descripcion")
                    if descripcion and descripcion not in grupo["descripciones_observadas"]:
                        grupo["descripciones_observadas"].append(descripcion)
                    for evidencia in hallazgo.get("evidencias", []):
                        if not isinstance(evidencia, dict):
                            continue
                        identificador = str(evidencia.get("contenido_id") or "")
                        if not identificador or (ids_lote and identificador not in ids_lote):
                            continue
                        self._agregar_evidencia(grupo["evidencias"], evidencia)

        salida = []
        for dimension in dimensiones.values():
            hallazgos = []
            for grupo in dimension["hallazgos"].values():
                evidencias = list(grupo["evidencias"].values())
                if not evidencias:
                    continue
                hallazgos.append({
                    "etiqueta": grupo["etiqueta"],
                    "descripciones_observadas": grupo["descripciones_observadas"],
                    "cantidad_evidencias": len(evidencias),
                    "evidencias": evidencias,
                })
            if hallazgos:
                salida.append({
                    "nombre": dimension["nombre"],
                    "descripcion": dimension["descripcion"],
                    "origen": dimension["origen"],
                    "hallazgos": hallazgos,
                })
        return salida

    # ============================================================
    # CONSOLIDACIÓN DETERMINISTA INICIAL
    # ============================================================

    def _consolidar_categoria_inicial(
        self,
        datos: dict[str, Any],
        categoria: str,
        total_contenidos: int,
    ) -> list[dict[str, Any]]:

        grupos: dict[
            str,
            dict[str, Any],
        ] = {}

        for lote in datos.get("lotes", []):

            resultado = lote.get("resultado")

            if not resultado:
                continue

            universales = resultado.get(
                "hallazgos_universales",
                {},
            )

            hallazgos = universales.get(
                categoria,
                [],
            )

            for hallazgo in hallazgos:

                etiqueta = str(
                    hallazgo.get(
                        "etiqueta",
                        "",
                    )
                ).strip()

                if not etiqueta:
                    continue

                clave = self._normalizar(
                    etiqueta
                )

                if not clave:
                    continue

                if clave not in grupos:
                    grupos[clave] = {
                        "clave_normalizada": clave,
                        "etiquetas": set(),
                        "descripciones": [],
                        "confianzas": [],
                        "evidencias": {},
                        "lotes": set(),
                    }

                grupo = grupos[clave]

                grupo["etiquetas"].add(
                    etiqueta
                )

                numero_lote = lote.get(
                    "numero_lote"
                )

                if numero_lote is not None:
                    grupo["lotes"].add(
                        numero_lote
                    )

                descripcion = hallazgo.get(
                    "descripcion"
                )

                if (
                    descripcion
                    and descripcion
                    not in grupo["descripciones"]
                ):
                    grupo[
                        "descripciones"
                    ].append(
                        descripcion
                    )

                confianza = hallazgo.get(
                    "confianza"
                )

                if confianza is not None:
                    try:
                        grupo[
                            "confianzas"
                        ].append(
                            float(confianza)
                        )
                    except (
                        TypeError,
                        ValueError,
                    ):
                        pass

                for evidencia in hallazgo.get(
                    "evidencias",
                    [],
                ):
                    self._agregar_evidencia(
                        grupo["evidencias"],
                        evidencia,
                    )

        consolidados: list[
            dict[str, Any]
        ] = []

        for indice, grupo in enumerate(
            grupos.values(),
            start=1,
        ):
            consolidados.append(
                self._construir_hallazgo(
                    grupo=grupo,
                    total_contenidos=(
                        total_contenidos
                    ),
                    hallazgo_id=(
                        f"{categoria}_{indice}"
                    ),
                )
            )

        self._ordenar_hallazgos(
            categoria,
            consolidados,
        )

        return consolidados

    # ============================================================
    # DETECCIÓN SEMÁNTICA RELACIONAL
    # ============================================================

    def _hay_candidatos_semanticos(
        self,
        hallazgos: dict[
            str,
            list[dict[str, Any]],
        ],
    ) -> bool:

        return any(
            len(
                hallazgos.get(
                    categoria,
                    [],
                )
            )
            >= 2
            for categoria in CATEGORIAS
        )

    def _detectar_relaciones_semanticas(
        self,
        hallazgos: dict[str, list[dict[str, Any]]],
        evidencias_contexto: dict[str, dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """
        Ejecuta UNA resolución global del proveedor para todas las
        categorías. La misma operación devuelve relaciones semánticas
        y una lectura analítica general reutilizable.

        DATOS valida toda relación y toda referencia a contenido_id.
        No existe segunda pasada para INCIERTO: ante duda, no se fusiona.
        """
        evidencias_contexto = evidencias_contexto or {}

        respuesta = self.relation_provider.resolver_global(
            hallazgos=hallazgos,
            evidencias_contexto=evidencias_contexto,
        )

        relaciones_raw = respuesta.get("relaciones", {})
        if not isinstance(relaciones_raw, dict):
            relaciones_raw = {}

        propuesta_total: dict[str, list[dict[str, Any]]] = {
            categoria: [] for categoria in CATEGORIAS
        }
        
        auditoria_categorias: dict[str, dict[str, int]] = {}

        for categoria in CATEGORIAS:
            items = hallazgos.get(categoria, [])
            if len(items) < 2:
                continue

            propuestas = relaciones_raw.get(categoria, [])
            validada = self._validar_relaciones_categoria(
                propuestas=propuestas,
                hallazgos=items,
                permitir_incierto=False,
            )
            depuradas = self._depurar_relaciones_categoria(validada)
            propuesta_total[categoria] = depuradas

            cantidad_recibida = (
                len(propuestas) if isinstance(propuestas, list) else 0
            )

            auditoria_categorias[categoria] = {
                "propuestas_recibidas": cantidad_recibida,
                "propuestas_validadas": len(validada),
                "relaciones_aceptadas": len(depuradas),
                "descartadas_validacion": cantidad_recibida - len(validada),
                "descartadas_depuracion": len(validada) - len(depuradas),
            }

        lectura = self._validar_lectura_analitica(
            respuesta.get("lectura_analitica"),
            evidencias_contexto=evidencias_contexto,
        )

        return {
            "relaciones": propuesta_total,
            "lectura_analitica": lectura,
            "auditoria_consolidacion": {
                "version": "1.0",
                "categorias": auditoria_categorias,
            },
        }

    @staticmethod
    def _validar_lectura_analitica(
        lectura: Any,
        *,
        evidencias_contexto: dict[str, dict[str, Any]],
    ) -> dict[str, Any] | None:
        """Sanea el cierre sin permitir IDs ajenos a la ingesta."""
        if not isinstance(lectura, dict):
            return None

        ids_validos = {str(item) for item in evidencias_contexto.keys()}
        salida: dict[str, Any] = {
            "version": "1.0",
            "sintesis_general": str(
                lectura.get("sintesis_general") or ""
            ).strip(),
            "conclusiones": [],
            "argumentos": [],
            "tensiones": [],
            "advertencias": [],
        }

        especificaciones = {
            "conclusiones": ("titulo", "conclusion"),
            "argumentos": ("tema", "posicion", "argumento"),
            "tensiones": ("titulo", "descripcion"),
            "advertencias": ("titulo", "descripcion", "tipo"),
        }

        for clave, campos in especificaciones.items():
            items = lectura.get(clave, [])
            if not isinstance(items, list):
                continue

            for item in items[:5]:
                if not isinstance(item, dict):
                    continue

                limpio = {
                    campo: str(item.get(campo) or "").strip()
                    for campo in campos
                }

                ids = item.get("contenido_ids", [])
                if not isinstance(ids, list):
                    ids = []
                ids_limpios: list[str] = []
                for contenido_id in ids:
                    contenido_id = str(contenido_id).strip()
                    if (
                        contenido_id in ids_validos
                        and contenido_id not in ids_limpios
                    ):
                        ids_limpios.append(contenido_id)

                # Conclusiones, argumentos y tensiones deben ser
                # necesariamente trazables. Las advertencias
                # metodológicas pueden no depender de una evidencia.
                if clave != "advertencias" and not ids_limpios:
                    continue

                limpio["contenido_ids"] = ids_limpios
                salida[clave].append(limpio)

        if not salida["sintesis_general"] and not any(
            salida[clave]
            for clave in (
                "conclusiones",
                "argumentos",
                "tensiones",
                "advertencias",
            )
        ):
            return None

        return salida

    def _validar_relaciones_categoria(
        self,
        *,
        propuestas: list[dict[str, Any]],
        hallazgos: list[dict[str, Any]],
        permitir_incierto: bool,
    ) -> list[dict[str, Any]]:
        """Valida toda decisión del proveedor antes de aplicarla."""

        ids_validos = {
            str(hallazgo["_hallazgo_id"])
            for hallazgo in hallazgos
            if hallazgo.get("_hallazgo_id")
        }
        resultado: list[dict[str, Any]] = []

        if not isinstance(propuestas, list):
            return resultado

        for relacion in propuestas:
            if not isinstance(relacion, dict):
                continue

            tipo = str(relacion.get("tipo", "")).strip().upper()
            if tipo not in TIPOS_RELACION:
                continue
            if tipo == "INCIERTO" and not permitir_incierto:
                continue

            ids = relacion.get("ids", [])
            if not isinstance(ids, list):
                continue

            ids_limpios: list[str] = []
            for item in ids:
                item = str(item).strip()
                if item in ids_validos and item not in ids_limpios:
                    ids_limpios.append(item)

            try:
                confianza = float(relacion.get("confianza", 0))
            except (TypeError, ValueError):
                confianza = 0.0

            if tipo == "INCIERTO":
                if len(ids_limpios) >= 2:
                    resultado.append({
                        "tipo": "INCIERTO",
                        "ids": ids_limpios,
                        "confianza": confianza,
                    })
                continue

            if confianza < 0.85:
                continue

            if tipo == "EQUIVALENTE":
                if len(ids_limpios) < 2:
                    continue
                etiqueta = str(
                    relacion.get("etiqueta_canonica", "")
                ).strip()
                if not etiqueta:
                    continue
                resultado.append({
                    "tipo": "EQUIVALENTE",
                    "ids": ids_limpios,
                    "etiqueta_canonica": etiqueta,
                    "confianza": confianza,
                })
                continue

            if tipo == "ES_SUBCONCEPTO_DE":
                if len(ids_limpios) != 2:
                    continue
                origen = str(relacion.get("origen_id", "")).strip()
                destino = str(relacion.get("destino_id", "")).strip()
                if (
                    origen not in ids_limpios
                    or destino not in ids_limpios
                    or origen == destino
                ):
                    continue
                resultado.append({
                    "tipo": "ES_SUBCONCEPTO_DE",
                    "ids": ids_limpios,
                    "origen_id": origen,
                    "destino_id": destino,
                    "confianza": confianza,
                })
                continue

            if tipo == "RELACIONADO_CON" and len(ids_limpios) == 2:
                resultado.append({
                    "tipo": "RELACIONADO_CON",
                    "ids": ids_limpios,
                    "confianza": confianza,
                })

        return resultado

    @staticmethod
    def _depurar_relaciones_categoria(
        relaciones: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """
        Deduplica relaciones y evita que un hallazgo pertenezca
        a dos grupos EQUIVALENTE distintos.
        """

        equivalencias = [
            r for r in relaciones
            if r.get("tipo") == "EQUIVALENTE"
        ]
        otras = [
            r for r in relaciones
            if r.get("tipo") != "EQUIVALENTE"
        ]

        equivalencias.sort(
            key=lambda item: float(item.get("confianza", 0) or 0),
            reverse=True,
        )

        usados: set[str] = set()
        salida: list[dict[str, Any]] = []

        for relacion in equivalencias:
            ids = [str(item) for item in relacion.get("ids", [])]
            if any(item in usados for item in ids):
                continue
            usados.update(ids)
            salida.append(relacion)

        claves_vistas: set[tuple[Any, ...]] = set()
        for relacion in otras:
            tipo = str(relacion.get("tipo", ""))
            ids = tuple(sorted(
                str(item)
                for item in relacion.get("ids", [])
            ))
            clave = (tipo, ids)
            if clave in claves_vistas:
                continue
            claves_vistas.add(clave)
            salida.append(relacion)

        return salida

    # ============================================================
    # APLICACIÓN DE EQUIVALENCIAS
    # ============================================================

    def _aplicar_equivalencias(
        self,
        categoria: str,
        hallazgos: list[
            dict[str, Any]
        ],
        relaciones_equivalentes: list[
            dict[str, Any]
        ],
        total_contenidos: int,
    ) -> list[dict[str, Any]]:

        por_id = {
            hallazgo[
                "_hallazgo_id"
            ]: hallazgo
            for hallazgo in hallazgos
        }

        ids_fusionados: set[str] = set()

        finales: list[
            dict[str, Any]
        ] = []

        for numero_grupo, equivalencia in enumerate(
            relaciones_equivalentes,
            start=1,
        ):

            ids = equivalencia["ids"]

            miembros = [
                por_id[item]
                for item in ids
                if item in por_id
            ]

            if len(miembros) < 2:
                continue

            fusionado = (
                self._fusionar_hallazgos(
                    categoria=categoria,
                    miembros=miembros,
                    etiqueta_canonica=(
                        equivalencia[
                            "etiqueta_canonica"
                        ]
                    ),
                    total_contenidos=(
                        total_contenidos
                    ),
                    hallazgo_id=(
                        f"{categoria}_fusion_"
                        f"{numero_grupo}"
                    ),
                )
            )

            finales.append(
                fusionado
            )

            ids_fusionados.update(
                ids
            )

        # Todo hallazgo no fusionado se conserva.
        for hallazgo in hallazgos:

            if (
                hallazgo[
                    "_hallazgo_id"
                ]
                not in ids_fusionados
            ):
                finales.append(
                    hallazgo
                )

        self._ordenar_hallazgos(
            categoria,
            finales,
        )

        return finales

    def _fusionar_hallazgos(
        self,
        categoria: str,
        miembros: list[
            dict[str, Any]
        ],
        etiqueta_canonica: str,
        total_contenidos: int,
        hallazgo_id: str,
    ) -> dict[str, Any]:

        etiquetas: set[str] = set()

        descripciones: list[str] = []

        lotes: set[int] = set()

        evidencias: dict[
            str,
            dict[str, Any],
        ] = {}

        # Usamos las evidencias como base para una media
        # ponderada de confianza, en lugar de promediar
        # simplemente las medias de cada hallazgo.
        confianza_evidencias: list[
            float
        ] = []

        for hallazgo in miembros:

            etiqueta_original = hallazgo.get(
                "etiqueta"
            )

            if etiqueta_original:
                etiquetas.add(
                    str(etiqueta_original)
                )

            for variante in hallazgo.get(
                "variantes_etiqueta",
                [],
            ):
                if variante:
                    etiquetas.add(
                        str(variante)
                    )

            for descripcion in hallazgo.get(
                "descripciones_observadas",
                [],
            ):
                if (
                    descripcion
                    and descripcion
                    not in descripciones
                ):
                    descripciones.append(
                        descripcion
                    )

            for lote in hallazgo.get(
                "presente_en_lotes",
                [],
            ):
                if lote is not None:
                    lotes.add(lote)

            for evidencia in hallazgo.get(
                "evidencias",
                [],
            ):
                self._agregar_evidencia(
                    evidencias,
                    evidencia,
                )

        lista_evidencias = list(
            evidencias.values()
        )

        for evidencia in lista_evidencias:
            confianza_evidencias.append(
                self._confianza_evidencia(
                    evidencia
                )
            )

        cantidad = len(
            lista_evidencias
        )

        proporcion = (
            cantidad / total_contenidos
            if total_contenidos
            else 0
        )

        confianza_media = (
            sum(confianza_evidencias)
            / len(confianza_evidencias)
            if confianza_evidencias
            else None
        )

        return {
            "_hallazgo_id": hallazgo_id,
            "etiqueta": etiqueta_canonica,
            "variantes_etiqueta": sorted(
                etiquetas
            ),
            "cantidad_evidencias": cantidad,
            "proporcion_evidencias": round(
                proporcion,
                4,
            ),
            "confianza_media": (
                round(
                    confianza_media,
                    4,
                )
                if confianza_media
                is not None
                else None
            ),
            "presente_en_lotes": sorted(
                lotes
            ),
            "descripciones_observadas": (
                descripciones
            ),
            "evidencias": lista_evidencias,
            "consolidacion_semantica": True,
            "cantidad_hallazgos_fusionados": (
                len(miembros)
            ),
            "hallazgos_origen_ids": [
                str(miembro["_hallazgo_id"])
                for miembro in miembros
            ],
        }

    # ============================================================
    # CONSTRUCCIÓN DE HALLAZGO DETERMINISTA
    # ============================================================

    def _construir_hallazgo(
        self,
        grupo: dict[str, Any],
        total_contenidos: int,
        hallazgo_id: str,
    ) -> dict[str, Any]:

        evidencias = list(
            grupo["evidencias"].values()
        )

        cantidad = len(evidencias)

        proporcion = (
            cantidad / total_contenidos
            if total_contenidos
            else 0
        )

        confianzas = grupo[
            "confianzas"
        ]

        confianza_media = (
            sum(confianzas)
            / len(confianzas)
            if confianzas
            else None
        )

        etiquetas = sorted(
            grupo["etiquetas"]
        )

        return {
            "_hallazgo_id": hallazgo_id,
            "etiqueta": etiquetas[0],
            "variantes_etiqueta": etiquetas,
            "cantidad_evidencias": cantidad,
            "proporcion_evidencias": round(
                proporcion,
                4,
            ),
            "confianza_media": (
                round(
                    confianza_media,
                    4,
                )
                if confianza_media
                is not None
                else None
            ),
            "presente_en_lotes": sorted(
                grupo["lotes"]
            ),
            "descripciones_observadas": (
                grupo["descripciones"]
            ),
            "evidencias": evidencias,
            "consolidacion_semantica": False,
        }

    # ============================================================
    # EVIDENCIAS
    # ============================================================

    def _agregar_evidencia(
        self,
        destino: dict[
            str,
            dict[str, Any],
        ],
        evidencia: dict[str, Any],
    ) -> None:

        contenido_id = evidencia.get(
            "contenido_id"
        )

        if not contenido_id:
            return

        contenido_id = str(
            contenido_id
        )

        existente = destino.get(
            contenido_id
        )

        if existente is None:
            destino[
                contenido_id
            ] = evidencia
            return

        confianza_nueva = (
            self._confianza_evidencia(
                evidencia
            )
        )

        confianza_actual = (
            self._confianza_evidencia(
                existente
            )
        )

        if confianza_nueva > confianza_actual:
            destino[
                contenido_id
            ] = evidencia

    # ============================================================
    # ORDENAMIENTO
    # ============================================================

    def _ordenar_hallazgos(
        self,
        categoria: str,
        hallazgos: list[
            dict[str, Any]
        ],
    ) -> None:

        # Entidades siempre alfabéticas.
        #
        # Evitamos que el orden visual de personas pueda
        # interpretarse como valoración o ranking.

        if categoria == "entidades":

            hallazgos.sort(
                key=lambda item: (
                    self._normalizar(
                        str(
                            item.get(
                                "etiqueta",
                                "",
                            )
                        )
                    )
                )
            )

            return

        # Para categorías conceptuales el orden técnico
        # utiliza cantidad de evidencia y etiqueta.
        #
        # Esto describe recurrencia de hallazgos, no una
        # valoración de personas u opciones.

        hallazgos.sort(
            key=lambda item: (
                -int(
                    item.get(
                        "cantidad_evidencias",
                        0,
                    )
                    or 0
                ),
                self._normalizar(
                    str(
                        item.get(
                            "etiqueta",
                            "",
                        )
                    )
                ),
            )
        )

    # ============================================================
    # UTILIDADES
    # ============================================================

    @staticmethod
    def _confianza_evidencia(
        evidencia: dict[str, Any],
    ) -> float:

        try:
            return float(
                evidencia.get(
                    "confianza"
                )
                or 0
            )
        except (
            TypeError,
            ValueError,
        ):
            return 0.0

    @staticmethod
    def _normalizar(
        texto: str,
    ) -> str:

        texto = texto.lower().strip()

        texto = unicodedata.normalize(
            "NFKD",
            texto,
        )

        texto = "".join(
            caracter
            for caracter in texto
            if not unicodedata.combining(
                caracter
            )
        )

        texto = re.sub(
            r"[^a-z0-9]+",
            " ",
            texto,
        )

        texto = re.sub(
            r"\s+",
            " ",
            texto,
        )

        return texto.strip()