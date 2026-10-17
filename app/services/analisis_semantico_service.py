# app/service/analisis_semantico_service

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.contenido import Contenido
from app.models.escucha_contexto import EscuchaContexto
from app.services.semantic.gemini_relation_provider import (
    GeminiRelationProvider,
)

from app.services.interpretacion_contextual_service import (
    InterpretacionContextualService,
)
from app.services.resultado_semantico_service import (
    ResultadoSemanticoService,
)
from app.services.semantic.batch_runner import (
    ResultadoLoteSemantico,
    SemanticBatchRunner,
)
from app.services.semantic.consolidator import SemanticConsolidator
from app.services.semantic.gemini_backend import GeminiSemanticBackend
from app.services.presentacion_contextual_service import (
    PresentacionContextualService,
)
from app.analytics.reporting.plan_informe_contextual import (
    PlanInformeContextual,
)

class AnalisisSemanticoService:
    """
    Orquestador productivo del análisis semántico de DATOS.

    Flujo:
        Ingesta persistida
            -> EntradaSemantica
            -> SemanticBatchRunner
            -> SemanticBackend
            -> SemanticConsolidator
            -> ResultadoSemantico persistido

    Este servicio:
    - no usa archivos JSON intermedios;
    - no depende de scripts externos;
    - no modifica la evidencia original;
    - conserva trazabilidad hacia contenido_id;
    - persiste el resultado final en PostgreSQL.
    """

    CONTRATO_VERSION = "1.0"
    TAMANO_LOTE_DEFAULT = 25
    MODELO_DEFAULT = "gemini-3.5-flash-lite"

    def __init__(
        self,
        *,
        tamano_lote: int = TAMANO_LOTE_DEFAULT,
        modelo: str = MODELO_DEFAULT,
    ) -> None:
        self.tamano_lote = tamano_lote
        self.modelo = modelo

        self.interpretacion_service = (
            InterpretacionContextualService()
        )

        self.resultado_service = (
            ResultadoSemanticoService()
        )

        self.presentacion_contextual_service = (
            PresentacionContextualService()
        )
        self.plan_informe_contextual = (
            PlanInformeContextual()
        )
        self.consolidador = SemanticConsolidator()

    def analizar_ingesta(
        self,
        db: Session,
        ingesta_id: UUID,
        *,
        marco_analisis: str | None = None,
    ):
        """
        Ejecuta el análisis semántico completo de una Ingesta
        y persiste el resultado.

        Una llamada a este método realiza todo el circuito.
        """

        # =====================================================
        # 1. PREPARAR EVIDENCIA DESDE POSTGRESQL
        # =====================================================

        entrada = (
            self.interpretacion_service
            .preparar_entrada_semantica(
                db,
                ingesta_id,
                marco_analisis=marco_analisis,
            )
        )

        total_contenidos = len(entrada.contenidos)

        if total_contenidos == 0:
            raise ValueError(
                "La ingesta no contiene evidencia textual "
                "analizable."
            )

        # =====================================================
        # 2. CREAR BACKEND
        # =====================================================

        backend = GeminiSemanticBackend(
            model=self.modelo,
        )

        # =====================================================
        # 3. EJECUTAR ANÁLISIS POR LOTES
        # =====================================================

        runner = SemanticBatchRunner(
            backend=backend,
            tamano_lote=self.tamano_lote,
        )

        lotes = runner.ejecutar(entrada)

        # =====================================================
        # 4. CONVERTIR RESULTADOS AL CONTRATO DEL CONSOLIDADOR
        # =====================================================

        datos_parciales = self._preparar_para_consolidacion(
            entrada=entrada,
            lotes=lotes,
        )

        # =====================================================
        # 5. DETERMINAR ESTADO DE EJECUCIÓN
        # =====================================================

        lotes_exitosos = [
            lote
            for lote in lotes
            if lote.resultado is not None
            and lote.error is None
        ]

        lotes_fallidos = [
            lote
            for lote in lotes
            if lote.error is not None
        ]

        if not lotes_exitosos:
            errores = [
                lote.error
                for lote in lotes_fallidos
                if lote.error
            ]

            return self.resultado_service.guardar(
                db,
                ingesta_id=ingesta_id,
                contrato_version=self.CONTRATO_VERSION,
                backend_nombre=backend.nombre,
                backend_version=backend.version,
                modelo=self.modelo,
                estado="FALLIDO",
                total_contenidos=total_contenidos,
                total_lotes=len(lotes),
                metodo_consolidacion=None,
                resultado=None,
                metadata_analisis={
                    "tamano_lote": self.tamano_lote,
                    "lotes_exitosos": 0,
                    "lotes_fallidos": len(lotes_fallidos),
                },
                error=" | ".join(errores) or (
                    "No se obtuvo ningún lote analizado."
                ),
            )

        # =====================================================
        # 6. CONSOLIDAR
        # =====================================================

        consolidado = self.consolidador.consolidar(
            datos_parciales
        )

        estado = (
            "ANALIZADO"
            if not lotes_fallidos
            else "PARCIAL"
        )

        errores = [
            {
                "numero_lote": lote.numero_lote,
                "error": lote.error,
            }
            for lote in lotes_fallidos
        ]

        # =====================================================
        # 7. PERSISTIR RESULTADO FINAL
        # =====================================================

        registro = self.resultado_service.guardar(
            db,
            ingesta_id=ingesta_id,
            contrato_version=self.CONTRATO_VERSION,
            backend_nombre=backend.nombre,
            backend_version=backend.version,
            modelo=self.modelo,
            estado=estado,
            total_contenidos=total_contenidos,
            total_lotes=len(lotes),
            metodo_consolidacion=consolidado.get(
                "metodo_consolidacion"
            ),
            resultado=consolidado,
            metadata_analisis={
                "tamano_lote": self.tamano_lote,
                "lotes_exitosos": len(lotes_exitosos),
                "lotes_fallidos": len(lotes_fallidos),
                "errores_lotes": errores,
            },
            error=(
                None
                if not lotes_fallidos
                else (
                    f"{len(lotes_fallidos)} lote(s) "
                    "no pudieron analizarse."
                )
            ),
        )

        return registro
    
    # =========================================================
    # PRESENTACIÓN CONTEXTUAL
    # =========================================================

    def generar_presentacion(
        self,
        db: Session,
        ingesta_id: UUID,
        escucha_id: UUID,
    ) -> dict[str, Any]:
        """
        Construye una presentación contextual a partir del último
        resultado semántico persistido.

        Arquitectura:

        1. recupera evidencia original;
        2. recupera el Marco;
        3. interpreta exclusivamente el Marco;
        4. clasifica TODA la evidencia por lotes;
        5. valida cobertura y conflictos;
        6. DATOS calcula cantidades y proporciones;
        7. genera por separado los bloques humanos complementarios.

        El proveedor interpreta.
        DATOS valida, deduplica, cuenta y calcula.
        """

        # =====================================================
        # 1. RESULTADO SEMÁNTICO EXISTENTE
        # =====================================================

        resultado_persistido = (
            self.resultado_service.obtener_ultimo(
                db,
                ingesta_id,
            )
        )

        if resultado_persistido is None:
            raise ValueError(
                "La ingesta todavía no posee "
                "un resultado semántico."
            )

        if not resultado_persistido.resultado:
            raise ValueError(
                "El resultado semántico no contiene "
                "información analizable."
            )

        # =====================================================
        # 2. EVIDENCIA ORIGINAL DE ESTA INGESTA
        # =====================================================

        contenidos = (
            db.query(Contenido)
            .filter(
                Contenido.ingesta_id == ingesta_id
            )
            .order_by(Contenido.creado_en.asc())
            .all()
        )

        if not contenidos:
            raise ValueError(
                "La ingesta no posee contenidos."
            )

        contexto_id = contenidos[0].contexto_id

        ids_validos: set[str] = set()
        evidencias: list[dict[str, Any]] = []

        for contenido in contenidos:

            contenido_id = str(contenido.id)

            ids_validos.add(contenido_id)

            tipo = getattr(
                contenido.tipo,
                "value",
                contenido.tipo,
            )

            evidencias.append(
                {
                    "contenido_id": contenido_id,
                    "tipo": str(tipo),
                    "autor": (
                        contenido.autor_visible_original
                        or "Autor no disponible"
                    ),
                    "texto": (
                        contenido.texto_original
                        or ""
                    ),
                }
            )

        # =====================================================
        # 3. MARCO DE INTERPRETACIÓN DE LA ESCUCHA
        # =====================================================

        vinculo = (
            db.query(EscuchaContexto)
            .filter(
                EscuchaContexto.escucha_id == escucha_id,
                EscuchaContexto.contexto_id == contexto_id,
            )
            .first()
        )

        if vinculo is None:
            raise ValueError(
                "La evidencia seleccionada no pertenece "
                "a esta Escucha."
            )

        escucha = vinculo.escucha

        if escucha is None:
            raise ValueError(
                "No se pudo recuperar la Escucha asociada."
            )

        marco_analisis = str(
            escucha.marco_analisis or ""
        ).strip()

        if not marco_analisis:
            raise ValueError(
                "Esta Escucha todavía no posee un "
                "Marco de interpretación."
            )

        # =====================================================
        # 4. PROVEEDOR
        # =====================================================

        provider = GeminiRelationProvider(
            modelo=self.modelo,
        )

        # =====================================================
        # 5. EJECUCIÓN CONTEXTUAL PERSISTENTE
        # =====================================================

        marco_hash = (
            self.presentacion_contextual_service
            .calcular_marco_hash(marco_analisis)
        )

        ejecucion_contextual = (
            self.presentacion_contextual_service
            .obtener_reutilizable(
                db,
                escucha_id=escucha_id,
                ingesta_id=ingesta_id,
                resultado_semantico_id=(
                    resultado_persistido.id
                ),
                marco_hash=marco_hash,
                contrato_version=self.CONTRATO_VERSION,
            )
        )

        # Todavía no conocemos el universo elegible.
        # Si la ejecución no existe, se crea después de
        # construirlo en la sección 6.

        contexto_interpretado = None

        if ejecucion_contextual is not None:
            contexto_interpretado = (
                ejecucion_contextual.contexto_interpretado
            )

        if not contexto_interpretado:
            contexto_interpretado = (
                provider.interpretar_contexto(
                    marco_analisis=marco_analisis,
                )
            )

        foco = str(
            contexto_interpretado.get("foco")
            or ""
        ).strip()

        estructura = str(
            contexto_interpretado.get(
                "estructura"
            )
            or "OTRA"
        ).strip().upper()

        categorias_contexto_raw = (
            contexto_interpretado.get(
                "categorias"
            )
            or []
        )

        categorias_contexto: list[str] = []
        categorias_vistas: set[str] = set()

        for categoria in categorias_contexto_raw:

            etiqueta = str(
                categoria or ""
            ).strip()

            if not etiqueta:
                continue

            clave = etiqueta.casefold()

            if clave in categorias_vistas:
                continue

            categorias_vistas.add(clave)
            categorias_contexto.append(
                etiqueta
            )

        # Mapa para validar categorías sin alterar
        # la etiqueta original devuelta al usuario.
        categoria_canonica_por_clave = {
            categoria.casefold(): categoria
            for categoria in categorias_contexto
        }

        # =====================================================
        # 6. UNIVERSO ELEGIBLE
        # =====================================================

        evidencias_elegibles = [
            evidencia
            for evidencia in evidencias
            if str(
                evidencia.get("texto") or ""
            ).strip()
        ]

        ids_elegibles: set[str] = {
            str(evidencia["contenido_id"])
            for evidencia
            in evidencias_elegibles
        }

        if not evidencias_elegibles:
            raise ValueError(
                "La ingesta no posee evidencia textual "
                "elegible para interpretación contextual."
            )

        if ejecucion_contextual is None:
            ejecucion_contextual = (
                self.presentacion_contextual_service.crear(
                    db,
                    escucha_id=escucha_id,
                    ingesta_id=ingesta_id,
                    resultado_semantico_id=(
                        resultado_persistido.id
                    ),
                    marco_analisis=marco_analisis,
                    contrato_version=self.CONTRATO_VERSION,
                    total_evidencias=len(
                        evidencias_elegibles
                    ),
                    backend_nombre=provider.nombre,
                    backend_version=provider.version,
                    modelo=provider.modelo,
                )
            )

        if not ejecucion_contextual.contexto_interpretado:
            ejecucion_contextual = (
                self.presentacion_contextual_service
                .guardar_contexto_interpretado(
                    db,
                    ejecucion_contextual,
                    contexto_interpretado,
                )
            )

        # =====================================================
        # 7. CLASIFICACIÓN CONTEXTUAL POR LOTES
        # =====================================================

        tamano_lote_contextual = (
            self.tamano_lote
            if self.tamano_lote > 0
            else self.TAMANO_LOTE_DEFAULT
        )

        clasificaciones_persistidas = dict(
            ejecucion_contextual.clasificaciones or {}
        )

        ids_ya_procesados = set(
            clasificaciones_persistidas.keys()
        )
        total_recuperadas = len(
            ids_ya_procesados
        )
        evidencias_pendientes = [
            evidencia
            for evidencia in evidencias_elegibles
            if str(evidencia["contenido_id"])
            not in ids_ya_procesados
        ]

        clasificaciones_crudas: list[
            dict[str, Any]
        ] = list(
            clasificaciones_persistidas.values()
        )

        lotes_contextuales: list[
            dict[str, Any]
        ] = []

        numero_lote = 0

        for inicio in range(
            0,
            len(evidencias_pendientes),
            tamano_lote_contextual,
        ):

            numero_lote += 1

            lote = evidencias_pendientes[
                inicio:
                inicio + tamano_lote_contextual
            ]

            ids_lote: set[str] = {
                str(
                    evidencia["contenido_id"]
                )
                for evidencia in lote
            }
            
            print(
                f"\n[CONTEXTUAL] Procesando lote "
                f"{numero_lote} | "
                f"entrada={len(lote)}"
            )

            clasificaciones_lote = (
                provider
                .clasificar_evidencias_contextuales(
                    contexto_interpretado=(
                        contexto_interpretado
                    ),
                    evidencias=lote,
                )
            )

            print(
                f"[CONTEXTUAL] Lote "
                f"{numero_lote} recibido | "
                f"salida={len(clasificaciones_lote)}"
            )

            if not isinstance(
                clasificaciones_lote,
                list,
            ):
                clasificaciones_lote = []

            ids_salida_lista: list[str] = []

            for item in clasificaciones_lote:

                if not isinstance(item, dict):
                    continue

                contenido_id = str(
                    item.get(
                        "contenido_id"
                    )
                    or ""
                ).strip()

                if contenido_id:
                    ids_salida_lista.append(
                        contenido_id
                    )

            ids_salida_set = set(
                ids_salida_lista
            )

            ids_faltantes_lote = (
                ids_lote
                - ids_salida_set
            )

            ids_extra_lote = (
                ids_salida_set
                - ids_lote
            )

            ids_duplicados_lote: set[str] = {
                contenido_id
                for contenido_id
                in ids_salida_set
                if ids_salida_lista.count(
                    contenido_id
                ) > 1
            }

            lote_completo = (
                not ids_faltantes_lote
                and not ids_extra_lote
                and not ids_duplicados_lote
                and len(ids_salida_lista)
                == len(ids_lote)
            )

            lotes_contextuales.append(
                {
                    "numero_lote": (
                        numero_lote
                    ),
                    "cantidad_entrada": (
                        len(lote)
                    ),
                    "cantidad_salida": (
                        len(
                            ids_salida_lista
                        )
                    ),
                    "completo": (
                        lote_completo
                    ),
                    "faltantes": sorted(
                        ids_faltantes_lote
                    ),
                    "extras": sorted(
                        ids_extra_lote
                    ),
                    "duplicados": sorted(
                        ids_duplicados_lote
                    ),
                }
            )

            clasificaciones_lote_normalizadas: list[
                dict[str, Any]
            ] = []

            errores_metodologicos_lote: list[
                dict[str, str]
            ] = []

            for item in clasificaciones_lote:
                (
                    clasificacion_normalizada,
                    error_normalizacion,
                ) = self._normalizar_clasificacion_contextual(
                    item,
                    ids_elegibles=ids_elegibles,
                    estructura=estructura,
                    categoria_canonica_por_clave=(
                        categoria_canonica_por_clave
                    ),
                )

                if clasificacion_normalizada is not None:
                    clasificaciones_lote_normalizadas.append(
                        clasificacion_normalizada
                    )
                else:
                    errores_metodologicos_lote.append(
                        {
                            "contenido_id": str(
                                item.get("contenido_id") or ""
                            )
                            if isinstance(item, dict)
                            else "",
                            "error": (
                                error_normalizacion
                                or "ERROR_DESCONOCIDO"
                            ),
                        }
                    )

            lote_metodologicamente_valido = (
                lote_completo
                and not errores_metodologicos_lote
                and len(
                    clasificaciones_lote_normalizadas
                ) == len(ids_lote)
            )

            # Completamos la auditoría del lote ya creada.
            lotes_contextuales[-1][
                "metodologicamente_valido"
            ] = lote_metodologicamente_valido

            lotes_contextuales[-1][
                "errores_metodologicos"
            ] = errores_metodologicos_lote

            if lote_metodologicamente_valido:
                ejecucion_contextual = (
                    self.presentacion_contextual_service
                    .guardar_clasificaciones(
                        db,
                        ejecucion_contextual,
                        clasificaciones_lote_normalizadas,
                    )
                )

                # La validación global consume exactamente
                # la misma versión aceptada y persistida.
                clasificaciones_crudas.extend(
                    clasificaciones_lote_normalizadas
                )
            else:
                # Un lote no aceptado no se convierte en
                # checkpoint persistente.
                #
                # Conservamos la salida cruda únicamente para
                # que la auditoría global pueda reflejar
                # problemas de cobertura.
                clasificaciones_crudas.extend(
                    clasificaciones_lote
                )

        # =====================================================
        # 8. VALIDACIÓN GLOBAL DE CLASIFICACIONES
        # =====================================================

        clasificacion_por_id: dict[
            str,
            dict[str, Any],
        ] = {}

        ids_conflicto: set[str] = set()

        ids_salida_fuera_universo: set[str] = set()

        ids_estado_invalido: set[str] = set()

        for item in clasificaciones_crudas:

            contenido_id = ""

            if isinstance(item, dict):
                contenido_id = str(
                    item.get("contenido_id") or ""
                ).strip()

            (
                nueva_clasificacion,
                error_normalizacion,
            ) = self._normalizar_clasificacion_contextual(
                item,
                ids_elegibles=ids_elegibles,
                estructura=estructura,
                categoria_canonica_por_clave=(
                    categoria_canonica_por_clave
                ),
            )

            if nueva_clasificacion is None:

                if (
                    error_normalizacion
                    == "FUERA_DE_UNIVERSO"
                    and contenido_id
                ):
                    ids_salida_fuera_universo.add(
                        contenido_id
                    )

                elif (
                    error_normalizacion
                    == "ESTADO_INVALIDO"
                    and contenido_id
                ):
                    ids_estado_invalido.add(
                        contenido_id
                    )

                continue

            contenido_id = nueva_clasificacion[
                "contenido_id"
            ]

            anterior = clasificacion_por_id.get(
                contenido_id
            )

            if anterior is None:
                clasificacion_por_id[
                    contenido_id
                ] = nueva_clasificacion
                continue

            # Un duplicado idéntico no cambia
            # la interpretación.
            if anterior == nueva_clasificacion:
                continue

            # Dos interpretaciones diferentes
            # del mismo contenido generan conflicto.
            ids_conflicto.add(
                contenido_id
            )

        # Ningún conflicto se resuelve por orden.
        # Eliminamos la clasificación para que quede
        # explícitamente identificado como conflicto.
        for contenido_id in ids_conflicto:

            clasificacion_por_id.pop(
                contenido_id,
                None,
            )

        # =====================================================
        # 9. COBERTURA
        # =====================================================

        ids_evaluados = set(
            clasificacion_por_id.keys()
        )

        ids_no_evaluados = (
            ids_elegibles
            - ids_evaluados
            - ids_conflicto
        )

        # =====================================================
        # 10. ESTADOS
        # =====================================================

        ids_responde: set[str] = set()

        ids_responde_no_clasificable: set[
            str
        ] = set()

        ids_no_responde: set[str] = set()

        for (
            contenido_id,
            item,
        ) in clasificacion_por_id.items():

            estado = item["estado"]

            if estado == "RESPONDE":
                ids_responde.add(
                    contenido_id
                )

            elif (
                estado
                == "RESPONDE_PERO_NO_CLASIFICABLE"
            ):
                ids_responde_no_clasificable.add(
                    contenido_id
                )

            elif estado == "NO_RESPONDE":
                ids_no_responde.add(
                    contenido_id
                )

        # =====================================================
        # 11. AGRUPACIÓN DETERMINISTA
        # =====================================================

        categorias_resultado: list[
            dict[str, Any]
        ] = []

        ids_responde_sin_categoria: set[
            str
        ] = set()

        # ---------------------------------------------
        # CERRADA
        #
        # Conservamos exactamente el orden en que
        # las categorías aparecen en el Marco.
        # ---------------------------------------------

        if estructura == "CERRADA":

            for categoria in categorias_contexto:

                contenido_ids = sorted(
                    contenido_id
                    for contenido_id
                    in ids_responde
                    if (
                        clasificacion_por_id[
                            contenido_id
                        ].get("categoria")
                        == categoria
                    )
                )

                categorias_resultado.append(
                    {
                        "etiqueta": categoria,
                        "cantidad": len(
                            contenido_ids
                        ),
                        "contenido_ids": (
                            contenido_ids
                        ),
                    }
                )

            # Una RESPONDE sin categoría en estructura
            # cerrada no debería sobrevivir a la validación.
            # La registramos igualmente si ocurriera.
            ids_responde_sin_categoria = {
                contenido_id
                for contenido_id
                in ids_responde
                if not (
                    clasificacion_por_id[
                        contenido_id
                    ].get("categoria")
                )
            }

        # ---------------------------------------------
        # ABIERTA / DIMENSIONAL / OTRA
        #
        # No fabricamos categorías para producir
        # artificialmente un gráfico.
        # ---------------------------------------------

        else:

            ids_responde_sin_categoria = set(
                ids_responde
            )

        # =====================================================
        # 12. CANTIDADES Y PROPORCIONES
        # =====================================================

        total_clasificable = sum(
            item["cantidad"]
            for item
            in categorias_resultado
        )

        for item in categorias_resultado:

            cantidad = item["cantidad"]

            item["proporcion"] = (
                cantidad
                / total_clasificable
                if total_clasificable
                else 0.0
            )

        # =====================================================
        # 13. INVARIANTE DE COBERTURA
        # =====================================================

        total_elegibles = len(
            ids_elegibles
        )

        total_explicados = (
            len(ids_responde)
            + len(
                ids_responde_no_clasificable
            )
            + len(ids_no_responde)
            + len(ids_conflicto)
            + len(ids_no_evaluados)
        )

        estados_union = (
            ids_responde
            | ids_responde_no_clasificable
            | ids_no_responde
            | ids_conflicto
            | ids_no_evaluados
        )

        cobertura_completa = (
            total_explicados
            == total_elegibles
        )

        cobertura_ids_completa = (
            estados_union
            == ids_elegibles
        )

        # También verificamos disjunción real.
        estados_lista = [
            ids_responde,
            ids_responde_no_clasificable,
            ids_no_responde,
            ids_conflicto,
            ids_no_evaluados,
        ]

        estados_disjuntos = True

        for indice_a in range(
            len(estados_lista)
        ):
            for indice_b in range(
                indice_a + 1,
                len(estados_lista),
            ):
                if (
                    estados_lista[indice_a]
                    & estados_lista[indice_b]
                ):
                    estados_disjuntos = False

        # =====================================================
        # 14. ESTADO DE LOS LOTES
        # =====================================================

        lotes_incompletos = [
            lote
            for lote in lotes_contextuales
            if not lote["completo"]
        ]

        procesamiento_lotes_completo = (
            len(lotes_incompletos) == 0
            and set(
                clasificacion_por_id.keys()
            ) == ids_elegibles
        )
        # Cobertura estructural:
        # todas las evidencias elegibles están explicadas
        # por exactamente uno de los estados de auditoría.
        cobertura_ids_completa = (
            estados_union
            == ids_elegibles
        )

        # Cobertura operativa completa:
        # además de estar todas identificadas, ninguna
        # quedó sin evaluar, en conflicto o con errores
        # estructurales del proveedor.
        cobertura_completa = (
            cobertura_ids_completa
            and estados_disjuntos
            and not ids_no_evaluados
            and not ids_conflicto
            and procesamiento_lotes_completo
            and not ids_salida_fuera_universo
            and not ids_estado_invalido
        )
        
        # =====================================================
        # 15. PRESENTACIÓN COMPLEMENTARIA
        #
        # Esta llamada ya NO calcula el resultado
        # contextual principal.
        # =====================================================

        # PRUEBA CONTROLADA:
        # aislamos la clasificación contextual.
        # La presentación complementaria se reactivará
        # después de validar cobertura y clasificación.

        propuesta_presentacion = {
            "sintesis": "",
            "temas_principales": [],
            "expresiones": [],
            "temas_atencion": [],
        }

        # =====================================================
        # 16. BLOQUES HUMANOS
        # =====================================================

        temas_principales = (
            self._validar_bloques_presentacion(
                propuesta_presentacion.get(
                    "temas_principales"
                )
                or [],
                ids_validos,
            )
        )

        expresiones = (
            self._validar_bloques_presentacion(
                propuesta_presentacion.get(
                    "expresiones"
                )
                or [],
                ids_validos,
            )
        )

        temas_atencion = (
            self._validar_bloques_presentacion(
                propuesta_presentacion.get(
                    "temas_atencion"
                )
                or [],
                ids_validos,
            )
        )

        sintesis = str(
            propuesta_presentacion.get(
                "sintesis"
            )
            or ""
        ).strip()
        # =====================================================
        # 17. RESULTADO CONTEXTUAL ESTRUCTURADO
        #
        # Este objeto conserva exactamente el contrato
        # contextual ya validado.
        #
        # El Plan de Informe lo consume, pero no lo modifica.
        # =====================================================

        resultado_contextual = {

            "foco": foco,

            "tipo_estructura": (
                estructura
            ),

            "categorias_contexto": (
                categorias_contexto
            ),

            "total_elegibles": (
                total_elegibles
            ),

            "total_responde": len(
                ids_responde
            ),

            "total_clasificable": (
                total_clasificable
            ),

            "opciones": (
                categorias_resultado
            ),

            "responde_sin_categoria": (
                sorted(
                    ids_responde_sin_categoria
                )
            ),

            "cantidad_responde_sin_categoria": (
                len(
                    ids_responde_sin_categoria
                )
            ),

            "responde_no_clasificable": (
                sorted(
                    ids_responde_no_clasificable
                )
            ),

            "cantidad_responde_no_clasificable": (
                len(
                    ids_responde_no_clasificable
                )
            ),

            "no_responde": sorted(
                ids_no_responde
            ),

            "cantidad_no_responde": (
                len(ids_no_responde)
            ),

            "conflictos": sorted(
                ids_conflicto
            ),

            "cantidad_conflictos": (
                len(ids_conflicto)
            ),

            "no_evaluados": sorted(
                ids_no_evaluados
            ),

            "cantidad_no_evaluados": (
                len(ids_no_evaluados)
            ),

            "cobertura_completa": (
                cobertura_completa
            ),

            "cobertura_ids_completa": (
                cobertura_ids_completa
            ),

            "estados_disjuntos": (
                estados_disjuntos
            ),

            "procesamiento_lotes_completo": (
                procesamiento_lotes_completo
            ),

            "lotes": (
                lotes_contextuales
            ),
        }

        # =====================================================
        # 18. PLAN DE INFORME CONTEXTUAL
        #
        # Decide cómo conviene presentar el resultado.
        # No reclasifica ni recalcula evidencia.
        # =====================================================

        plan_informe = (
            self.plan_informe_contextual.construir(
                contexto_interpretado=(
                    contexto_interpretado
                ),
                resultado_contextual=(
                    resultado_contextual
                ),
                resultado_semantico=(
                    resultado_persistido.resultado
                ),
            )
        )
        # =====================================================
        # 19. EVIDENCIA ORIGINAL PARA TRAZABILIDAD HUMANA
        #
        # No modifica V4 ni vuelve a consultar IA.
        # Enriquecemos la presentación con los contenidos que ya
        # fueron recuperados de PostgreSQL al inicio del método.
        # =====================================================

        evidencias_originales = {
            str(evidencia["contenido_id"]): {
                "contenido_id": str(evidencia["contenido_id"]),
                "autor": str(
                    evidencia.get("autor")
                    or "Autor no disponible"
                ),
                "texto": str(evidencia.get("texto") or ""),
            }
            for evidencia in evidencias
        }

        # =====================================================
        # 20. LECTURA ANALÍTICA PERSISTIDA
        #
        # Se reutiliza la lectura cualitativa producida durante
        # la consolidación semántica global. No ejecuta IA ni
        # recalcula hallazgos. DATOS vuelve a validar aquí la
        # trazabilidad antes de exponerla al informe.
        # =====================================================

        lectura_analitica = (
            self._preparar_lectura_analitica(
                resultado=(
                    resultado_persistido.resultado
                    if isinstance(
                        resultado_persistido.resultado,
                        dict,
                    )
                    else {}
                ),
                ids_validos=ids_validos,
            )
        )

        # =====================================================
        # 21. CONCLUSIONES DETERMINISTAS
        #
        # El informe debe responder al Marco sin ejecutar una
        # nueva interpretación con IA. Las conclusiones se apoyan
        # exclusivamente en resultados ya consolidados.
        # =====================================================

        conclusiones: list[dict[str, Any]] = []

        if estructura == "CERRADA":
            for opcion in categorias_resultado:
                cantidad = int(opcion.get("cantidad") or 0)
                proporcion = float(opcion.get("proporcion") or 0.0)

                conclusiones.append(
                    {
                        "tema": str(opcion.get("etiqueta") or ""),
                        "conclusion": (
                            f"{cantidad} de {total_clasificable} contenidos "
                            f"clasificables ({proporcion * 100:.1f}%) fueron "
                            "asociados a esta opción del Marco."
                        ),
                        "cantidad_evidencias": cantidad,
                        "contenido_ids": list(
                            opcion.get("contenido_ids") or []
                        ),
                    }
                )
        else:
            hallazgos_semanticos = (
                resultado_persistido.resultado.get("hallazgos")
                if isinstance(resultado_persistido.resultado, dict)
                else {}
            ) or {}

            temas_consolidados = list(
                hallazgos_semanticos.get("temas") or []
            )

            temas_consolidados.sort(
                key=lambda item: int(
                    item.get("cantidad_evidencias") or 0
                ),
                reverse=True,
            )

            for tema in temas_consolidados[:6]:
                etiqueta = str(tema.get("etiqueta") or "").strip()
                descripcion = str(
                    tema.get("descripcion") or ""
                ).strip()
                cantidad = int(
                    tema.get("cantidad_evidencias") or 0
                )
                ids_tema = [
                    str(evidencia.get("contenido_id"))
                    for evidencia in (tema.get("evidencias") or [])
                    if isinstance(evidencia, dict)
                    and evidencia.get("contenido_id")
                ]

                if not etiqueta:
                    continue

                conclusion = descripcion or (
                    f"Se identificaron {cantidad} evidencias asociadas "
                    "a este tema dentro de la captura analizada."
                )

                conclusiones.append(
                    {
                        "tema": etiqueta,
                        "conclusion": conclusion,
                        "cantidad_evidencias": cantidad,
                        "contenido_ids": ids_tema,
                    }
                )

        # =====================================================
        # 22. SALIDA
        # =====================================================

        return {
            "ingesta_id": str(
                ingesta_id
            ),

            "resultado_semantico_id": str(
                resultado_persistido.id
            ),

            "marco_analisis": (
                marco_analisis
            ),

            "sintesis": sintesis,

            "conclusiones": conclusiones,

            "lectura_analitica": lectura_analitica,

            "evidencias_originales": evidencias_originales,

            "resultado_contextual": (
                resultado_contextual
            ),

            "plan_informe": (
                plan_informe
            ),

            "temas_principales": (
                temas_principales
            ),

            "expresiones": (
                expresiones
            ),

            "temas_atencion": (
                temas_atencion
            ),

            "metadata": {

                "provider": (
                    provider.nombre
                ),

                "provider_version": (
                    provider.version
                ),

                "modelo": (
                    provider.modelo
                ),

                "total_evidencias_disponibles": (
                    len(evidencias)
                ),

                "total_evidencias_elegibles": (
                    total_elegibles
                ),

                "total_clasificaciones_recuperadas": (
                    total_recuperadas
                ),

                "total_evidencias_pendientes_al_inicio": (
                    len(evidencias_pendientes)
                ),

                "total_evidencias_explicadas": (
                    total_explicados
                ),

                "cantidad_lotes_contextuales": (
                    len(
                        lotes_contextuales
                    )
                ),

                "cantidad_lotes_incompletos": (
                    len(
                        lotes_incompletos
                    )
                ),

                "ids_salida_fuera_universo": (
                    sorted(
                        ids_salida_fuera_universo
                    )
                ),

                "ids_estado_invalido": (
                    sorted(
                        ids_estado_invalido
                    )
                ),

                "criterio": (
                    "INTERPRETACION_CONTEXTUAL_"
                    "POR_LOTES_V2"
                ),
            },
        }

    def presentar_observatorio_historico(
        self,
        *,
        marco_congelado: str,
        informe: dict[str, Any],
        captura_id: str,
    ) -> dict[str, Any]:
        """Presenta una clasificación histórica YA guardada, sin Gemini.

        No incorpora la captura a un corte ni modifica su estado.
        El plan es exploratorio: no inventa una interpretación del Marco.
        """
        from collections import Counter

        if not marco_congelado.strip():
            raise ValueError("La ejecución no tiene Marco congelado.")
        if informe.get("tipo") != "CLASIFICACION_INDIVIDUAL_HISTORICA_SIN_PERSISTENCIA":
            raise ValueError("El informe no es una clasificación histórica compatible.")
        if informe.get("dentro_periodo_corte") is not False:
            raise ValueError("Este método sólo admite evidencia histórica externa al corte.")

        clasificaciones = informe.get("clasificaciones")
        referencias = informe.get("referencias_por_contenido_id")
        if not isinstance(clasificaciones, list) or not isinstance(referencias, dict):
            raise ValueError("El informe carece de evidencia auditable.")
        ids = [str(item.get("contenido_id") or "") for item in clasificaciones]
        if not ids or any(not item for item in ids) or len(ids) != len(set(ids)):
            raise ValueError("Las clasificaciones tienen identificadores inválidos o duplicados.")
        if set(ids) != set(referencias):
            raise ValueError("No coinciden clasificaciones y referencias originales.")
        if len(ids) != informe.get("total_analizados"):
            raise ValueError("No coincide el total analizado con las clasificaciones.")

        conteos = Counter(str(item.get("valoracion_dirigida") or "INDETERMINABLE")
                          for item in clasificaciones)
        distribucion = dict(sorted(conteos.items()))
        if distribucion != informe.get("distribucion"):
            raise ValueError("La distribución guardada no coincide con las evidencias.")
        resultado_contextual = {
            "tipo_estructura": "OTRA",
            "total_elegibles": len(ids),
            "total_clasificable": len(ids),
            "distribucion_valoracion_dirigida": distribucion,
        }
        plan = self.plan_informe_contextual.construir(
            contexto_interpretado={"estructura": "OTRA", "foco": marco_congelado},
            resultado_contextual=resultado_contextual,
            resultado_semantico=None,
        )
        return {
            "tipo": "INFORME_SOCIAL_HISTORICO",
            "estado": "HISTORICO_FUERA_DEL_CORTE",
            "captura_id": captura_id,
            "ejecucion_referencia": informe.get("ejecucion_referencia"),
            "marco_analisis": marco_congelado,
            "identidad": informe.get("identidad"),
            "plataforma": informe.get("plataforma"),
            "fecha_publicacion": informe.get("fecha_publicacion"),
            "resultado_contextual": resultado_contextual,
            "plan_informe": plan,
            "distribucion": distribucion,
            "total_analizados": len(ids),
            "excluidos": informe.get("excluidos") or [],
            "clasificaciones": clasificaciones,
            "referencias_por_contenido_id": referencias,
            "advertencia": (
                "Captura histórica fuera del período del corte. No representa "
                "un resultado del corte ni un punto de la curva temporal. "
                "Las valoraciones dirigidas no equivalen al tono general."
            ),
        }

    def presentar_observatorio_desde_analisis(
        self, *, marco_congelado: str, analisis: dict[str, Any],
        entrada, cobertura: dict[str, Any], captura_id: str,
    ) -> dict[str, Any]:
        """Reconstruye un informe desde evidencia y análisis ya guardados.

        No ejecuta Gemini, no incorpora datos a un corte y no usa JSON de React.
        Rechaza cualquier desacople entre evidencia y clasificación.
        """
        from collections import Counter
        from app.schemas.clasificacion_observatorio import ClasificacionObservatorio

        if not marco_congelado.strip():
            raise ValueError("El corte no tiene Marco congelado.")
        clasificacion = ClasificacionObservatorio.model_validate(
            analisis.get("clasificacion_observatorio")
        )
        originales = {str(c.contenido_id): c for c in entrada.contenidos}
        ids = [str(c.contenido_id) for c in clasificacion.clasificaciones]
        referencias = cobertura.get("referencias_por_contenido_id") or {}
        if (not ids or len(ids) != len(set(ids)) or
                set(ids) != set(originales) or set(ids) != set(referencias)):
            raise ValueError("Las clasificaciones no corresponden exactamente a la evidencia original.")
        referencias_analisis = (analisis.get("cobertura") or {}).get("referencias_por_contenido_id") or {}
        if set(referencias_analisis) != set(ids):
            raise ValueError("El universo del análisis guardado no coincide con el MHTML.")
        if str(analisis.get("ejecucion_referencia")) != str(entrada.ingesta_id):
            raise ValueError("El análisis pertenece a otra ejecución.")
        conteo = Counter(c.valoracion_dirigida for c in clasificacion.clasificaciones)
        distribucion = dict(conteo)
        contexto = {"estructura": "OTRA", "foco": marco_congelado}
        resultado_contextual = {
            "tipo_estructura": "OTRA", "total_elegibles": len(ids),
            "total_clasificable": len(ids),
            "distribucion_valoracion_dirigida": distribucion,
        }
        plan = self.plan_informe_contextual.construir(
            contexto_interpretado=contexto,
            resultado_contextual=resultado_contextual,
            resultado_semantico=analisis.get("resultado_semantico"),
        )
        return {
            "tipo": "INFORME_OBSERVATORIO_DESDE_EVIDENCIA",
            "estado": "HISTORICO_FUERA_DEL_CORTE" if analisis.get("dentro_periodo_corte") is False else "ANALISIS_NO_INCORPORADO",
            "captura_id": captura_id,
            "ejecucion_referencia": analisis["ejecucion_referencia"],
            "marco_analisis": marco_congelado,
            "identidad": analisis.get("identidad"),
            "plataforma": analisis.get("plataforma"),
            "fecha_publicacion": analisis.get("fecha_publicacion"),
            "resultado_contextual": resultado_contextual,
            "plan_informe": plan,
            "resultado_semantico": analisis.get("resultado_semantico"),
            "distribucion": distribucion,
            "total_analizados": len(ids),
            "excluidos": cobertura.get("excluidos") or [],
            "clasificaciones": [c.model_dump(mode="json") for c in clasificacion.clasificaciones],
            "referencias_por_contenido_id": referencias,
            "evidencias_originales": {
                k: {"contenido_id": k, "texto": v.texto,
                    "autor": referencias[k].get("autor_publico"),
                    "fecha": referencias[k].get("fecha_comentario")}
                for k, v in originales.items()
            },
            "advertencia": (
                "La publicación está fuera del período del corte; no integra O1 ni su curva."
                if analisis.get("dentro_periodo_corte") is False
                else "Análisis disponible, aún no incorporado a la ejecución del corte."
            ),
        }

    @classmethod
    def _preparar_lectura_analitica(
        cls,
        *,
        resultado: dict[str, Any],
        ids_validos: set[str],
    ) -> dict[str, Any] | None:
        """
        Recupera y sanea la lectura analítica ya persistida.

        No interpreta ni recalcula nada. Sólo:
        - conserva los bloques conocidos del contrato;
        - elimina referencias a contenido_id inexistentes;
        - deduplica IDs preservando el orden;
        - descarta elementos vacíos.
        """

        lectura = resultado.get("lectura_analitica")

        if not isinstance(lectura, dict):
            return None

        sintesis_general = str(
            lectura.get("sintesis_general") or ""
        ).strip()

        def ids_limpios(item: dict[str, Any]) -> list[str]:
            return cls._validar_ids_presentacion(
                item.get("contenido_ids") or [],
                ids_validos,
            )

        conclusiones: list[dict[str, Any]] = []
        for item in lectura.get("conclusiones") or []:
            if not isinstance(item, dict):
                continue

            titulo = str(item.get("titulo") or "").strip()
            conclusion = str(
                item.get("conclusion") or ""
            ).strip()
            contenido_ids = ids_limpios(item)

            if not titulo and not conclusion:
                continue

            # Una conclusión analítica debe conservar evidencia
            # trazable para exponerse como hallazgo.
            if not contenido_ids:
                continue

            conclusiones.append(
                {
                    "titulo": titulo,
                    "conclusion": conclusion,
                    "contenido_ids": contenido_ids,
                }
            )

        argumentos: list[dict[str, Any]] = []
        for item in lectura.get("argumentos") or []:
            if not isinstance(item, dict):
                continue

            tema = str(item.get("tema") or "").strip()
            posicion = str(
                item.get("posicion") or ""
            ).strip()
            argumento = str(
                item.get("argumento") or ""
            ).strip()
            contenido_ids = ids_limpios(item)

            if not tema and not posicion and not argumento:
                continue

            if not contenido_ids:
                continue

            argumentos.append(
                {
                    "tema": tema,
                    "posicion": posicion,
                    "argumento": argumento,
                    "contenido_ids": contenido_ids,
                }
            )

        tensiones: list[dict[str, Any]] = []
        for item in lectura.get("tensiones") or []:
            if not isinstance(item, dict):
                continue

            titulo = str(item.get("titulo") or "").strip()
            descripcion = str(
                item.get("descripcion") or ""
            ).strip()
            contenido_ids = ids_limpios(item)

            if not titulo and not descripcion:
                continue

            if not contenido_ids:
                continue

            tensiones.append(
                {
                    "titulo": titulo,
                    "descripcion": descripcion,
                    "contenido_ids": contenido_ids,
                }
            )

        advertencias: list[dict[str, Any]] = []
        for item in lectura.get("advertencias") or []:
            if not isinstance(item, dict):
                continue

            titulo = str(item.get("titulo") or "").strip()
            descripcion = str(
                item.get("descripcion") or ""
            ).strip()
            tipo = str(item.get("tipo") or "").strip()
            contenido_ids = ids_limpios(item)

            if not titulo and not descripcion:
                continue

            # Las advertencias metodológicas pueden ser válidas
            # sin estar asociadas a un comentario particular.
            advertencias.append(
                {
                    "titulo": titulo,
                    "descripcion": descripcion,
                    "tipo": tipo,
                    "contenido_ids": contenido_ids,
                }
            )

        if not any(
            (
                sintesis_general,
                conclusiones,
                argumentos,
                tensiones,
                advertencias,
            )
        ):
            return None

        return {
            "sintesis_general": sintesis_general,
            "conclusiones": conclusiones,
            "argumentos": argumentos,
            "tensiones": tensiones,
            "advertencias": advertencias,
        }

    @staticmethod
    def _normalizar_clasificacion_contextual(
        item: dict[str, Any],
        *,
        ids_elegibles: set[str],
        estructura: str,
        categoria_canonica_por_clave: dict[str, str],
    ) -> tuple[dict[str, Any] | None, str | None]:
        """
        Valida y normaliza una clasificación contextual individual.

        Devuelve:
        - clasificación normalizada + None, si es válida;
        - None + motivo, si no puede aceptarse.

        Esta función es la frontera previa a la persistencia:
        PostgreSQL sólo debe recibir clasificaciones aceptadas
        metodológicamente por DATOS.
        """

        if not isinstance(item, dict):
            return None, "FORMATO_INVALIDO"

        contenido_id = str(
            item.get("contenido_id") or ""
        ).strip()

        if not contenido_id:
            return None, "CONTENIDO_ID_VACIO"

        if contenido_id not in ids_elegibles:
            return None, "FUERA_DE_UNIVERSO"

        estado = str(
            item.get("estado") or ""
        ).strip().upper()

        estados_validos = {
            "RESPONDE",
            "RESPONDE_PERO_NO_CLASIFICABLE",
            "NO_RESPONDE",
        }

        if estado not in estados_validos:
            return None, "ESTADO_INVALIDO"

        categoria_raw = item.get("categoria")

        categoria = (
            str(categoria_raw).strip()
            if categoria_raw is not None
            else None
        )

        if not categoria:
            categoria = None

        # Sólo RESPONDE puede conservar categoría.
        if estado != "RESPONDE":
            categoria = None

        # En estructura cerrada, RESPONDE debe utilizar
        # exclusivamente una categoría definida por el Marco.
        if (
            estructura == "CERRADA"
            and estado == "RESPONDE"
        ):
            if categoria is None:
                estado = (
                    "RESPONDE_PERO_NO_CLASIFICABLE"
                )
            else:
                categoria_canonica = (
                    categoria_canonica_por_clave.get(
                        categoria.casefold()
                    )
                )

                if categoria_canonica is None:
                    estado = (
                        "RESPONDE_PERO_NO_CLASIFICABLE"
                    )
                    categoria = None
                else:
                    categoria = categoria_canonica

        return {
            "contenido_id": contenido_id,
            "estado": estado,
            "categoria": categoria,
        }, None
    # =========================================================
    # VALIDACIÓN DE PRESENTACIÓN
    # =========================================================

    @staticmethod
    def _validar_ids_presentacion(
        ids_propuestos: list[Any],
        ids_validos: set[str],
    ) -> list[str]:

        salida: list[str] = []
        vistos: set[str] = set()

        for valor in ids_propuestos:
            contenido_id = str(valor)

            if contenido_id not in ids_validos:
                continue

            if contenido_id in vistos:
                continue

            vistos.add(contenido_id)
            salida.append(contenido_id)

        return salida

    def _validar_bloques_presentacion(
        self,
        bloques: list[dict[str, Any]],
        ids_validos: set[str],
    ) -> list[dict[str, Any]]:

        salida: list[dict[str, Any]] = []

        for bloque in bloques:
            etiqueta = str(
                bloque.get("etiqueta") or ""
            ).strip()

            if not etiqueta:
                continue

            contenido_ids = (
                self._validar_ids_presentacion(
                    bloque.get("contenido_ids")
                    or [],
                    ids_validos,
                )
            )

            hallazgos_originales: list[str] = []

            for hallazgo in (
                bloque.get("hallazgos_originales")
                or []
            ):
                valor = str(hallazgo).strip()

                if (
                    valor
                    and valor
                    not in hallazgos_originales
                ):
                    hallazgos_originales.append(valor)

            salida.append(
                {
                    "etiqueta": etiqueta,
                    "descripcion": str(
                        bloque.get("descripcion")
                        or ""
                    ).strip(),
                    "cantidad_evidencias": len(
                        contenido_ids
                    ),
                    "contenido_ids": contenido_ids,
                    "hallazgos_originales": (
                        hallazgos_originales
                    ),
                }
            )

        return salida
    
    # =========================================================
    # ADAPTADOR BATCH RUNNER -> CONSOLIDADOR
    # =========================================================

    @staticmethod
    def _preparar_para_consolidacion(
        *,
        entrada,
        lotes: list[ResultadoLoteSemantico],
    ) -> dict[str, Any]:

        lotes_serializados: list[dict[str, Any]] = []

        for lote in lotes:
            resultado_serializado = None

            if lote.resultado is not None:
                resultado_serializado = (
                    lote.resultado.model_dump(
                        mode="json",
                        exclude_none=True,
                    )
                )

            lotes_serializados.append(
                {
                    "numero_lote": lote.numero_lote,
                    "total_lotes": lote.total_lotes,
                    "contenidos": lote.contenidos,
                    "contenido_ids": lote.contenido_ids,
                    "estado": (
                        "COMPLETADO"
                        if lote.resultado is not None
                        and lote.error is None
                        else "FALLIDO"
                    ),
                    "error": lote.error,
                    "resultado": resultado_serializado,
                }
            )

        # Índice transitorio de evidencia original.
        #
        # Su finalidad es permitir que el consolidador consulte
        # únicamente las evidencias necesarias cuando exista una
        # ambigüedad semántica.
        #
        # No modifica la evidencia original.
        # No implica que todo este contenido deba enviarse al LLM.
        # El índice existe solamente como contexto disponible durante
        # la consolidación.

        evidencias_contexto = {
            str(contenido.contenido_id): contenido.model_dump(
                mode="json",
                exclude_none=True,
            )
            for contenido in entrada.contenidos
        }

        return {
            "ingesta_id": str(entrada.ingesta_id),
            "fecha_captura": (
                entrada.fecha_captura.isoformat()
                if entrada.fecha_captura
                else None
            ),
            "total_contenidos": len(
                entrada.contenidos
            ),
            "total_lotes": len(lotes),
            "lotes": lotes_serializados,

            # Contexto auxiliar para consolidación evidence-aware.
            # No forma parte de los hallazgos consolidados finales.
            "evidencias_contexto": evidencias_contexto,
        }