# app\services\serie_evolutiva_proyecto_service.py

from __future__ import annotations

from collections import defaultdict
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.services.cronologia_proyecto_service import (
    CronologiaProyectoService,
)
from app.services.conocimiento_proyecto_service import (
    ConocimientoProyectoService,
)


class SerieEvolutivaProyectoService:
    """
    Construye series observables del Proyecto a partir del
    conocimiento transversal homologado.

    Responsabilidades:
    - reutilizar la homologación semántica del Proyecto;
    - conservar trazabilidad por corte;
    - deduplicar evidencias por contenido_id;
    - calcular métricas de forma determinística.

    No reanaliza contenidos.
    No modifica resultados semánticos históricos.
    No persiste resultados.

    La equivalencia semántica pertenece a
    ConocimientoProyectoService.

    La medición pertenece a DATOS.
    """

    def __init__(
        self,
        conocimiento_service: (
            ConocimientoProyectoService | None
        ) = None,
    ) -> None:
        self.conocimiento_service = (
            conocimiento_service
            if conocimiento_service is not None
            else ConocimientoProyectoService()
        )

    @staticmethod
    def _preparar_cortes(
        lectura: dict[str, Any],
    ) -> tuple[
        list[dict[str, Any]],
        dict[str, int],
    ]:

        cortes_salida: list[dict[str, Any]] = []
        totales_por_corte: dict[str, int] = {}

        for corte in lectura.get("cortes", []):

            etiqueta_t = str(
                corte.get("etiqueta") or ""
            ).strip()

            if not etiqueta_t:
                continue

            tipo = str(
                corte.get("tipo") or ""
            ).strip()

            # ----------------------------------------------
            # T0 — baseline contextual del Proyecto.
            # Se incorpora a la línea temporal, pero no
            # se le inventa una métrica porcentual.
            # ----------------------------------------------
            if tipo == "CONTEXTO_INICIAL":

                cortes_salida.append(
                    {
                        "etiqueta": etiqueta_t,
                        "tipo": tipo,
                        "fecha_referencia": corte.get(
                            "fecha_referencia"
                        ),
                        "total_contenidos": None,
                        "es_baseline": True,
                        "medible": False,
                        "contexto": {
                            "estado": corte.get(
                                "estado"
                            ),
                            "titulo": (
                                corte.get("titulo")
                                or corte.get("nombre")
                                or "Contexto inicial"
                            ),
                        },
                    }
                )

                continue

            # ----------------------------------------------
            # T1...Tn — cortes cuantitativos medibles.
            # ----------------------------------------------
            if tipo != "INGESTA_ESCUCHA":
                continue

            resultado = corte.get(
                "resultado_semantico"
            )

            total = int(
                corte.get("cantidad_registros")
                or 0
            )

            if isinstance(resultado, dict):
                total = int(
                    resultado.get(
                        "total_contenidos",
                        total,
                    )
                    or total
                )

            totales_por_corte[
                etiqueta_t
            ] = total

            contexto = {
                "tipo_fuente": corte.get(
                    "tipo_fuente"
                ),
                "titulo": (
                    corte.get("titulo")
                    or corte.get("nombre")
                    or corte.get("escucha_nombre")
                ),
                "contexto_fuente_id": corte.get(
                    "contexto_fuente_id"
                ),
                "ingesta_id": corte.get(
                    "ingesta_id"
                ),
                "resultado_semantico_id": (
                    corte.get(
                        "resultado_semantico_id"
                    )
                ),
            }

            cortes_salida.append(
                {
                    "etiqueta": etiqueta_t,
                    "tipo": tipo,
                    "fecha_referencia": corte.get(
                        "fecha_referencia"
                    ),
                    "total_contenidos": total,
                    "es_baseline": False,
                    "medible": True,
                    "contexto": contexto,
                }
            )

        return (
            cortes_salida,
            totales_por_corte,
        )

    @staticmethod
    def _evidencias_por_corte(
        concepto: dict[str, Any],
    ) -> dict[str, set[str]]:

        salida: dict[str, set[str]] = (
            defaultdict(set)
        )

        observaciones = concepto.get(
            "observaciones",
            [],
        )

        if not isinstance(
            observaciones,
            list,
        ):
            return salida

        for observacion in observaciones:

            if not isinstance(
                observacion,
                dict,
            ):
                continue

            corte = str(
                observacion.get("corte")
                or ""
            )

            if not corte:
                continue

            contenido_ids = observacion.get(
                "contenido_ids",
                [],
            )

            if not isinstance(
                contenido_ids,
                list,
            ):
                continue

            salida[corte].update(
                str(contenido_id)
                for contenido_id
                in contenido_ids
                if contenido_id
            )

        return salida

    def construir(
        self,
        db: Session,
        proyecto_id: UUID,
    ) -> dict[str, Any]:

        lectura = (
            CronologiaProyectoService()
            .preparar_lectura_evolutiva(
                db,
                proyecto_id,
            )
        )

        conocimiento = (
            self.conocimiento_service.construir(
                db,
                proyecto_id,
                usar_resolucion_semantica=False,
            )
        )

        (
            cortes_salida,
            totales_por_corte,
        ) = self._preparar_cortes(
            lectura
        )

        series: list[dict[str, Any]] = []

        conocimiento_por_categoria = (
            conocimiento.get(
                "conocimiento",
                {},
            )
        )

        if not isinstance(
            conocimiento_por_categoria,
            dict,
        ):
            conocimiento_por_categoria = {}

        for (
            categoria,
            conceptos,
        ) in conocimiento_por_categoria.items():

            if not isinstance(
                conceptos,
                list,
            ):
                continue

            for concepto in conceptos:

                if not isinstance(
                    concepto,
                    dict,
                ):
                    continue

                concepto_id = str(
                    concepto.get(
                        "concepto_id"
                    )
                    or ""
                ).strip()

                nombre = str(
                    concepto.get(
                        "etiqueta"
                    )
                    or ""
                ).strip()

                if (
                    not concepto_id
                    or not nombre
                ):
                    continue

                evidencias_por_corte = (
                    self._evidencias_por_corte(
                        concepto
                    )
                )

                puntos: list[
                    dict[str, Any]
                ] = []

                cantidad_acumulada = 0
                total_acumulado = 0
                observado_alguna_vez = False

                for corte in cortes_salida:

                    etiqueta_t = corte[
                        "etiqueta"
                    ]

                    # T0 es baseline contextual:
                    # forma parte de la línea temporal,
                    # pero no tiene medición cuantitativa.
                    if corte.get("es_baseline"):
                        puntos.append(
                            {
                                "etiqueta": etiqueta_t,
                                "cantidad_evidencias": None,
                                "total_contenidos": None,
                                "valor_corte": None,
                                "cantidad_acumulada": None,
                                "total_acumulado": None,
                                "valor": None,
                            }
                        )
                        continue

                    total = (
                        totales_por_corte.get(
                            etiqueta_t,
                            0,
                        )
                    )

                    contenido_ids = (
                        evidencias_por_corte.get(
                            etiqueta_t,
                            set(),
                        )
                    )

                    # ------------------------------
                    # Medición propia del corte.
                    # ------------------------------
                    if contenido_ids:
                        cantidad = len(
                            contenido_ids
                        )
                    else:
                        cantidad = None

                    if (
                        cantidad is None
                        or total <= 0
                    ):
                        valor_corte = None
                    else:
                        valor_corte = round(
                            cantidad
                            / total
                            * 100,
                            2,
                        )

                    # ------------------------------
                    # Estado acumulado del Proyecto.
                    #
                    # El denominador incorpora todos
                    # los corpus observados desde T1.
                    #
                    # La ausencia de evidencia antes
                    # de la primera observación de un
                    # concepto NO equivale a cero.
                    #
                    # Una vez observado el concepto,
                    # un corte sin evidencia nueva no
                    # borra el conocimiento anterior.
                    # ------------------------------
                    if total > 0:
                        total_acumulado += total

                    if cantidad is not None:
                        cantidad_acumulada += cantidad
                        observado_alguna_vez = True

                    if (
                        observado_alguna_vez
                        and total_acumulado > 0
                    ):
                        valor_acumulado = round(
                            cantidad_acumulada
                            / total_acumulado
                            * 100,
                            2,
                        )

                        cantidad_acumulada_salida = (
                            cantidad_acumulada
                        )

                        total_acumulado_salida = (
                            total_acumulado
                        )
                    else:
                        valor_acumulado = None
                        cantidad_acumulada_salida = None
                        total_acumulado_salida = None

                    puntos.append(
                        {
                            "etiqueta": etiqueta_t,

                            # Valor observado exclusivamente
                            # dentro de este corte.
                            "cantidad_evidencias": cantidad,
                            "total_contenidos": total,
                            "valor_corte": valor_corte,

                            # Estado acumulado del concepto
                            # hasta este T.
                            "cantidad_acumulada": (
                                cantidad_acumulada_salida
                            ),
                            "total_acumulado": (
                                total_acumulado_salida
                            ),

                            # Contrato principal:
                            # valor = estado acumulado.
                            "valor": valor_acumulado,
                        }
                    )

                observados = sum(
                    1
                    for punto in puntos
                    if punto.get("valor_corte")
                    is not None
                )

                # Una evolución requiere evidencia
                # observable en al menos dos cortes.
                if observados < 2:
                    continue

                clave = (
                    f"{categoria}:"
                    f"{concepto_id}"
                )

                series.append(
                    {
                        "clave": clave,
                        "categoria": categoria,
                        "nombre": nombre,
                        "unidad": (
                            "PORCENTAJE_"
                            "CONTENIDOS_CON_EVIDENCIA"
                        ),
                        "puntos": puntos,
                    }
                )

        series.sort(
            key=lambda serie: max(
                (
                    punto["valor"]
                    for punto
                    in serie["puntos"]
                    if punto["valor"]
                    is not None
                ),
                default=0,
            ),
            reverse=True,
        )

        return {
            "proyecto_id": lectura[
                "proyecto_id"
            ],
            "proyecto_nombre": lectura[
                "proyecto_nombre"
            ],
            "unidad": (
                "PORCENTAJE_"
                "CONTENIDOS_CON_EVIDENCIA"
            ),
            "cortes": cortes_salida,
            "cantidad_series": len(
                series
            ),
            "series": series,
            "metadata": {
                "fuente_identidad": (
                    "CONOCIMIENTO_PROYECTO"
                ),
                "homologacion_semantica": True,
                "reanaliza_contenidos": False,
            },
        }