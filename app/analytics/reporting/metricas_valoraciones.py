# app\analytics\reporting\metricas_valoraciones.py

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any


VALORACIONES = (
    "POSITIVO",
    "NEGATIVO",
    "NEUTRO",
    "MIXTO",
    "INDETERMINABLE",
)


def calcular_metricas_valoraciones(
    clasificacion_observatorio: dict[str, Any],
    cobertura: dict[str, Any],
) -> dict[str, Any]:
    """
    Calcula métricas determinísticas por destinatario.

    Una intervención se cuenta una sola vez por destinatario.
    Los destinatarios no se fusionan por similitud textual.
    No infiere la identidad observada.
    No modifica clasificaciones.
    """
    clasificaciones = clasificacion_observatorio.get(
        "clasificaciones", []
    )

    ids_procesados = set(
        cobertura.get("contenido_ids_clasificados", [])
    )

    if len(ids_procesados) != cobertura["total_clasificados"]:
        raise ValueError(
            "La cobertura contiene identificadores inconsistentes."
        )

    ids_vistos: set[str] = set()
    por_destinatario: dict[str, dict[str, Any]] = {}

    for clasificacion in clasificaciones:
        contenido_id = str(clasificacion["contenido_id"])

        if contenido_id not in ids_procesados:
            raise ValueError(
                "Clasificación ajena a la cobertura procesada."
            )

        if contenido_id in ids_vistos:
            raise ValueError(
                "Una intervención aparece clasificada dos veces."
            )

        ids_vistos.add(contenido_id)

        destinatarios_en_intervencion: set[str] = set()

        for valoracion in clasificacion.get(
            "valoraciones_por_destinatario", []
        ):
            destinatario = str(
                valoracion["destinatario"]
            ).strip()

            tipo = str(valoracion["valoracion"])

            if not destinatario:
                raise ValueError("Destinatario vacío.")

            if tipo not in VALORACIONES:
                raise ValueError(
                    f"Valoración desconocida: {tipo}"
                )

            # Se conserva el nombre original.
            # No se equiparan automáticamente actores distintos.
            clave = destinatario.casefold()

            if clave in destinatarios_en_intervencion:
                raise ValueError(
                    "Una intervención contiene más de una "
                    "valoración para el mismo destinatario."
                )

            destinatarios_en_intervencion.add(clave)

            if clave not in por_destinatario:
                por_destinatario[clave] = {
                    "destinatario": destinatario,
                    "conteos": Counter(),
                    "contenido_ids": set(),
                }

            grupo = por_destinatario[clave]
            grupo["conteos"][tipo] += 1
            grupo["contenido_ids"].add(contenido_id)

    if ids_vistos != ids_procesados:
        raise ValueError(
            "Las clasificaciones no cubren todos los "
            "contenidos declarados como procesados."
        )

    resultados = []

    for grupo in por_destinatario.values():
        total = len(grupo["contenido_ids"])

        cantidades = {
            tipo: grupo["conteos"][tipo]
            for tipo in VALORACIONES
        }

        # INDETERMINABLE no equivale a NEUTRO.
        # Se conserva dentro del total, pero no se utiliza
        # para calcular proporciones de valoraciones definidas.
        total_determinable = (
            total - cantidades["INDETERMINABLE"]
        )

        proporciones = {
            tipo: (
                round(
                    cantidades[tipo] / total_determinable,
                    4,
                )
                if total_determinable > 0
                else None
            )
            for tipo in VALORACIONES
            if tipo != "INDETERMINABLE"
        }

        resultados.append({
            "destinatario": grupo["destinatario"],
            "total_intervenciones_con_valoracion": total,
            "total_valoraciones_determinables": (
                total_determinable
            ),
            "cantidades": cantidades,
            "proporciones_determinables": proporciones,
            "contenido_ids": sorted(grupo["contenido_ids"]),
        })

    resultados.sort(
        key=lambda item: (
            -item["total_intervenciones_con_valoracion"],
            item["destinatario"].casefold(),
        )
    )

    return {
        "version": "1.0",
        "estado_cobertura": cobertura.get("estado"),
        "total_intervenciones_esperadas": cobertura[
            "total_esperados"
        ],
        "total_intervenciones_procesadas": cobertura[
            "total_clasificados"
        ],
        "total_intervenciones_con_valoracion": len(
            {
                contenido_id
                for grupo in por_destinatario.values()
                for contenido_id in grupo["contenido_ids"]
            }
        ),
        "total_valoraciones_dirigidas": sum(
            item["total_intervenciones_con_valoracion"]
            for item in resultados
        ),
        "destinatarios": resultados,
        "reglas": {
            "unidad_observacion": "INTERVENCION",
            "unidad_valoracion": "INTERVENCION_DESTINATARIO",
            "destinatarios_no_fusionados": True,
            "indeterminable_no_es_neutro": True,
            "proporciones_sobre_determinables": True,
            "no_equivale_a_opinion_publica_general": True,
        },
    }
