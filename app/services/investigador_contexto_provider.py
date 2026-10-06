# app\services\investigador_contexto_provider.py

from __future__ import annotations

from abc import ABC, abstractmethod

from app.schemas.investigador_contexto import (
    InvestigadorContextoInput,
    ResultadoInvestigacionContexto,
)


class InvestigadorNoDisponibleError(RuntimeError):
    """
    Indica que un proveedor de investigación no puede ejecutar
    temporalmente la investigación.

    Debe utilizarse únicamente para problemas de disponibilidad:
    proveedor no configurado, cuota agotada, rate limit,
    indisponibilidad externa o errores equivalentes.

    No debe utilizarse para ocultar errores de programación,
    validación o incumplimientos del contrato.
    """

    pass


class InvestigadorContextoProvider(ABC):
    """
    Contrato común para proveedores capaces de ejecutar
    una investigación de Contexto Inicial.

    El proveedor recibe un plan ya construido por DATOS y
    devuelve evidencia estructurada conforme al contrato
    ResultadoInvestigacionContexto.
    """

    @property
    @abstractmethod
    def nombre(self) -> str:
        """
        Identificador estable del proveedor.
        """
        ...

    @property
    @abstractmethod
    def modelo(self) -> str:
        """
        Modelo utilizado por el proveedor.
        """
        ...

    @abstractmethod
    def esta_configurado(self) -> bool:
        """
        Indica si existen las credenciales/configuración mínimas
        necesarias para intentar una investigación.

        No garantiza que el proveedor esté disponible en ese
        momento.
        """
        ...

    @abstractmethod
    def investigar(
        self,
        entrada: InvestigadorContextoInput,
    ) -> ResultadoInvestigacionContexto:
        """
        Ejecuta una investigación conforme al plan recibido.

        Debe devolver información estructurada.

        No debe persistir fuentes, hallazgos ni modificar
        el Contexto Inicial. La persistencia pertenece a
        capas superiores de DATOS.
        """
        ...