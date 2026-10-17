# app/services/semantic/adaptador_consolidacion_observatorio.py


from __future__ import annotations

from typing import Any
from uuid import UUID

from app.schemas.entrada_semantica import EntradaSemantica
from app.services.semantic.batch_runner import (
    ResultadoLoteSemantico,
    reunir_clasificaciones_observatorio,
)
from app.services.semantic.consolidator import SemanticConsolidator


def preparar_consolidacion_observatorio(
    entrada: EntradaSemantica,
    lotes: list[ResultadoLoteSemantico],
) -> dict[str, Any]:
    """
    Prepara la consolidación del Observatorio.

    No llama a Gemini.
    No modifica los resultados originales.
    No persiste información.
    """
    if (
        (entrada.contexto.metadata or {}).get("modo_analisis")
        != "OBSERVATORIO_DIGITAL"
    ):
        raise ValueError(
            "La entrada no corresponde al Observatorio Digital."
        )

    ids_esperados = [
        UUID(str(contenido.contenido_id))
        for contenido in entrada.contenidos
    ]

    if not ids_esperados or len(ids_esperados) != len(set(ids_esperados)):
        raise ValueError(
            "La entrada debe contener evidencias únicas."
        )

    reunion = reunir_clasificaciones_observatorio(
        lotes,
        set(ids_esperados),
    )

    lotes_semanticos = []

    for lote in lotes:
        if lote.resultado is None:
            continue

        ids_lote = {
            str(UUID(str(identificador)))
            for identificador in lote.contenido_ids
        }
        resultado = lote.resultado.model_dump(mode="json")

        # El consolidador universal no valida por sí mismo
        # la pertenencia de cada evidencia a su lote.
        for seccion in (
            resultado.get("hallazgos_universales") or {},
        ):
            for hallazgos in seccion.values():
                if not isinstance(hallazgos, list):
                    continue
                for hallazgo in hallazgos:
                    for evidencia in hallazgo.get("evidencias", []):
                        if evidencia["contenido_id"] not in ids_lote:
                            raise ValueError(
                                "Hallazgo universal con evidencia "
                                "ajena al lote."
                            )

        contexto = resultado.get("hallazgos_contextuales") or {}
        for dimension in contexto.get("dimensiones_contextuales", []):
            for hallazgo in dimension.get("hallazgos", []):
                for evidencia in hallazgo.get("evidencias", []):
                    if evidencia["contenido_id"] not in ids_lote:
                        raise ValueError(
                            "Hallazgo contextual con evidencia "
                            "ajena al lote."
                        )

        lotes_semanticos.append({
            "numero_lote": lote.numero_lote,
            "contenido_ids": lote.contenido_ids,
            "resultado": resultado,
        })

    return {
        "reunion": reunion,
        "datos_consolidacion": {
            "ingesta_id": str(entrada.ingesta_id),
            "fecha_captura": entrada.fecha_captura.isoformat(),
            "total_contenidos": reunion.total_clasificados,
            "total_lotes": len(lotes),
            "lotes": lotes_semanticos,
            "evidencias_contexto": {
                str(contenido.contenido_id): {
                    "texto": contenido.texto,
                }
                for contenido in entrada.contenidos
                if str(contenido.contenido_id)
                in reunion.contenido_ids_clasificados
            },
        },
    }


def consolidar_observatorio(
    entrada: EntradaSemantica,
    lotes: list[ResultadoLoteSemantico],
    *,
    consolidador: SemanticConsolidator,
) -> dict[str, Any]:
    preparado = preparar_consolidacion_observatorio(
        entrada,
        lotes,
    )

    reunion = preparado["reunion"]

    if reunion.estado == "FALLIDO":
        hallazgos = None
    else:
        hallazgos = consolidador.consolidar(
            preparado["datos_consolidacion"]
        )

    return {
        "estado": reunion.estado,
        "cobertura": {
            "total_esperados": reunion.total_esperados,
            "total_clasificados": reunion.total_clasificados,
            "contenido_ids_clasificados": (
                reunion.contenido_ids_clasificados
            ),
            "contenido_ids_pendientes": (
                reunion.contenido_ids_pendientes
            ),
            "lotes_fallidos": reunion.lotes_fallidos,
        },
        "hallazgos_semanticos": hallazgos,
        "clasificacion_observatorio": (
            reunion.clasificacion.model_dump(mode="json")
        ),
    }
