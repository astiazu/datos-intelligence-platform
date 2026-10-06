# app\services\semantic\base.py
from __future__ import annotations

from abc import ABC, abstractmethod

from app.schemas.entrada_semantica import EntradaSemantica
from app.schemas.resultado_semantico import ResultadoSemanticoV1


class SemanticBackend(ABC):
    """
    Contrato que debe implementar cualquier motor capaz
    de interpretar evidencia normalizada de DATOS.

    El backend:
    - no conoce SQLAlchemy;
    - no consulta PostgreSQL;
    - no modifica evidencia;
    - no persiste resultados;
    - no depende del canal de adquisición;
    - recibe EntradaSemantica;
    - devuelve ResultadoSemanticoV1.
    """

    @property
    @abstractmethod
    def nombre(self) -> str:
        """
        Nombre identificable del backend.
        """
        raise NotImplementedError

    @property
    @abstractmethod
    def version(self) -> str:
        """
        Versión de la implementación del backend.
        """
        raise NotImplementedError

    @abstractmethod
    def analizar(
        self,
        entrada: EntradaSemantica,
    ) -> ResultadoSemanticoV1:
        """
        Analiza una Ingesta normalizada y devuelve
        un resultado compatible con el contrato
        semántico vigente.
        """
        raise NotImplementedError