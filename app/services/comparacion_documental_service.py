# app/services/comparacion_documental_service.py

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Literal


EstadoComparacionDocumental = Literal[
    "SIN_CAMBIOS",
    "MODIFICADO",
    "SIN_BASE_COMPARABLE",
]


@dataclass(frozen=True)
class ResultadoComparacionDocumental:
    estado: EstadoComparacionDocumental
    hash_anterior: str | None
    hash_actual: str | None


class ComparacionDocumentalService:
    """Compara textos recuperados sin inferir cambios semánticos.

    None representa ausencia de una versión comparable. La recuperación
    fallida o no intentada debe registrarse fuera de este servicio.
    """

    @staticmethod
    def _normalizar(contenido: str) -> str:
        return re.sub(r"\s+", " ", contenido).strip()

    @staticmethod
    def _hash(contenido: str) -> str:
        return hashlib.sha256(contenido.encode("utf-8")).hexdigest()

    def comparar(
        self,
        contenido_anterior: str | None,
        contenido_actual: str | None,
    ) -> ResultadoComparacionDocumental:
        anterior = (
            self._normalizar(contenido_anterior)
            if contenido_anterior is not None
            else None
        )
        actual = (
            self._normalizar(contenido_actual)
            if contenido_actual is not None
            else None
        )

        hash_anterior = self._hash(anterior) if anterior is not None else None
        hash_actual = self._hash(actual) if actual is not None else None

        if anterior is None or actual is None:
            estado: EstadoComparacionDocumental = "SIN_BASE_COMPARABLE"
        elif anterior == actual:
            estado = "SIN_CAMBIOS"
        else:
            estado = "MODIFICADO"

        return ResultadoComparacionDocumental(
            estado=estado,
            hash_anterior=hash_anterior,
            hash_actual=hash_actual,
        )
