"""Comparación pura de métricas observadas entre dos cortes O.

No estima valores faltantes ni modifica la base de datos.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Iterable

CAMPOS = ("reacciones", "comentarios_informados", "compartidos", "vistas")


@dataclass(frozen=True)
class CambioMetrica:
    anterior: int | None
    actual: int | None
    diferencia: int | None
    estado: str


def comparar_metricas(
    anterior: Mapping[str, int | None],
    actual: Mapping[str, int | None],
    *,
    campos: Iterable[str] = CAMPOS,
) -> dict[str, CambioMetrica]:
    """Un campo ausente equivale a no observado, nunca a cero."""
    resultado: dict[str, CambioMetrica] = {}
    for campo in campos:
        a = anterior.get(campo)
        b = actual.get(campo)
        for valor in (a, b):
            if valor is not None and (type(valor) is not int or valor < 0):
                raise ValueError(f"Métrica inválida: {campo}")
        if a is None or b is None:
            estado = "SIN_COMPARACION"
            diferencia = None
        else:
            diferencia = b - a
            estado = "SIN_CAMBIO" if diferencia == 0 else "CAMBIO_OBSERVADO"
        resultado[campo] = CambioMetrica(a, b, diferencia, estado)
    return resultado
