#app\services\planificador_contexto_provider.py

from __future__ import annotations

from abc import ABC, abstractmethod

from app.schemas.planificador_contexto import (
    PlanificadorContextoInput,
    PropuestaPlanInvestigacion,
)


class PlanificadorNoDisponibleError(RuntimeError):
    """
    Indica que un proveedor no puede utilizarse temporalmente.

    Ejemplos:
    - API key no configurada;
    - cuota o créditos agotados;
    - rate limit;
    - servicio externo temporalmente no disponible.

    Esta excepción permite intentar otro proveedor.
    """


class PlanificadorProvider(ABC):
    """
    Contrato común para cualquier proveedor capaz de
    generar un Plan de Investigación de Contexto.

    El proveedor:
    - recibe PlanificadorContextoInput;
    - devuelve PropuestaPlanInvestigacion;
    - no conoce SQLAlchemy;
    - no consulta PostgreSQL;
    - no persiste planes;
    - no busca fuentes;
    - no genera hallazgos.
    """

    @property
    @abstractmethod
    def nombre(self) -> str:
        raise NotImplementedError

    @property
    @abstractmethod
    def modelo(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def esta_configurado(self) -> bool:
        """
        Permite saber si el proveedor tiene la configuración
        mínima necesaria antes de intentar una llamada externa.
        """
        raise NotImplementedError

    @abstractmethod
    def generar(
        self,
        entrada: PlanificadorContextoInput,
    ) -> PropuestaPlanInvestigacion:
        raise NotImplementedError
