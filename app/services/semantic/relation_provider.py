# app/service/semantic/relation_provider.py

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class SemanticRelationProvider(ABC):
    """
    Contrato para proveedores capaces de resolver relaciones
    semánticas entre hallazgos.

    El proveedor interpreta.

    No fusiona hallazgos.
    No calcula frecuencias.
    No modifica evidencias.
    No persiste resultados.
    """

    @property
    @abstractmethod
    def nombre(self) -> str:
        raise NotImplementedError

    @property
    @abstractmethod
    def version(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def resolver(
        self,
        *,
        categoria: str,
        hallazgos: list[dict[str, Any]],
        evidencias_contexto: dict[str, dict[str, Any]] | None = None,
        usar_evidencia: bool = False,
    ) -> list[dict[str, Any]]:
        """
        Devuelve relaciones propuestas entre hallazgos.

        Tipos posibles:

        - EQUIVALENTE
        - ES_SUBCONCEPTO_DE
        - RELACIONADO_CON
        - INCIERTO

        usar_evidencia=False:
            primera resolución usando sólo estructura semántica.

        usar_evidencia=True:
            resolución contextual utilizando únicamente las
            evidencias asociadas a los hallazgos recibidos.
        """
        raise NotImplementedError
    def resolver_global(
        self,
        *,
        hallazgos: dict[str, list[dict[str, Any]]],
        evidencias_contexto: dict[str, dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """
        Resuelve en una sola operación las relaciones de todas las
        categorías y puede devolver una lectura analítica global.

        Implementación compatible por defecto: reutiliza ``resolver``
        categoría por categoría y NO genera lectura analítica. Los
        proveedores capaces de resolución global deben sobrescribirla.
        """
        relaciones: dict[str, list[dict[str, Any]]] = {}
        for categoria, items in hallazgos.items():
            relaciones[categoria] = (
                self.resolver(
                    categoria=categoria,
                    hallazgos=items,
                    evidencias_contexto=evidencias_contexto,
                    usar_evidencia=True,
                )
                if len(items) >= 2
                else []
            )
        return {
            "relaciones": relaciones,
            "lectura_analitica": None,
        }

