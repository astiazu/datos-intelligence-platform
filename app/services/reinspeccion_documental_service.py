# app/services/reinspeccion_documental_service.py

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from app.repositories.evidencia_digital_repository import EvidenciaDigitalRepository
from app.services.comparacion_documental_service import (
    ComparacionDocumentalService,
    ResultadoComparacionDocumental,
)


@dataclass(frozen=True)
class ResultadoReinspeccionDocumental:
    publicacion_id: UUID
    ejecucion_actual_id: UUID
    evidencia_anterior_id: UUID | None
    comparacion: ResultadoComparacionDocumental


class ReinspeccionDocumentalService:
    """Compara texto recuperado con la evidencia documental de un corte anterior.

    No realiza HTTP, no decide pertinencia y no persiste resultados.
    El llamador debe proporcionar contenido actual recuperado correctamente.
    """

    def __init__(self) -> None:
        self.evidencias = EvidenciaDigitalRepository()
        self.comparador = ComparacionDocumentalService()

    def comparar_con_anterior(
        self,
        db: Session,
        publicacion_id: UUID,
        ejecucion_actual_id: UUID,
        contenido_actual: str,
    ) -> ResultadoReinspeccionDocumental:
        if not isinstance(contenido_actual, str) or not contenido_actual.strip():
            raise ValueError("Se requiere contenido actual recuperado y no vacío.")

        anterior = self.evidencias.obtener_ultima_documental_anterior(
            db=db,
            publicacion_id=publicacion_id,
            ejecucion_actual_id=ejecucion_actual_id,
        )

        comparacion = self.comparador.comparar(
            contenido_anterior=anterior.contenido if anterior is not None else None,
            contenido_actual=contenido_actual,
        )

        return ResultadoReinspeccionDocumental(
            publicacion_id=publicacion_id,
            ejecucion_actual_id=ejecucion_actual_id,
            evidencia_anterior_id=anterior.id if anterior is not None else None,
            comparacion=comparacion,
        )
