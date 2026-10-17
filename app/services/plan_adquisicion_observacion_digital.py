# app\services\plan_adquisicion_observacion_digital.py

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PlanAdquisicionObservacionDigital:
    """
    Plan operativo para transformar el Marco de una ejecución
    de Observación Digital en búsquedas concretas.

    No representa evidencia.
    No modifica el Marco.
    No persiste datos.
    No interpreta resultados.

    Su función es servir como contrato entre:
    - la interpretación/preparación del Marco;
    - y los proveedores concretos de adquisición.
    """

    identidades: list[str]
    contextos: list[str]
    dimensiones: list[str]

    def esta_vacio(self) -> bool:
        return not (
            self.identidades
            or self.contextos
            or self.dimensiones
        )
