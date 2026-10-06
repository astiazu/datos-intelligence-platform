# app\services\planificador_contexto_selector.py

from __future__ import annotations

from collections.abc import Iterable

from app.schemas.planificador_contexto import (
    PlanificadorContextoInput,
    PropuestaPlanInvestigacion,
)
from app.services.planificador_contexto_provider import (
    PlanificadorNoDisponibleError,
    PlanificadorProvider,
)


class PlanificadorContextoSelector:
    """
    Selecciona el primer proveedor configurado y disponible.

    Sólo realiza fallback ante PlanificadorNoDisponibleError.

    Los errores de contrato, validación o programación no se ocultan
    intentando otro proveedor.
    """

    def __init__(
        self,
        proveedores: Iterable[PlanificadorProvider],
    ) -> None:
        self.proveedores = list(proveedores)

    def generar(
        self,
        entrada: PlanificadorContextoInput,
    ) -> tuple[
        PropuestaPlanInvestigacion,
        PlanificadorProvider,
    ]:
        configurados = [
            proveedor
            for proveedor in self.proveedores
            if proveedor.esta_configurado()
        ]

        if not configurados:
            raise PlanificadorNoDisponibleError(
                "No hay proveedores de planificación IA configurados."
            )

        errores: list[str] = []

        for proveedor in configurados:
            try:
                propuesta = proveedor.generar(entrada)

                return propuesta, proveedor

            except PlanificadorNoDisponibleError as exc:
                errores.append(
                    f"{proveedor.nombre}: {exc}"
                )

        detalle = "; ".join(errores)

        raise PlanificadorNoDisponibleError(
            "Los proveedores de planificación IA configurados "
            "no están disponibles temporalmente."
            + (f" Detalle: {detalle}" if detalle else "")
        )
