# app\repositories\evidencia_digital_repository.py

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ejecucion_observacion_digital import (
    EjecucionObservacionDigital,
)

from app.models.evidencia_digital import EvidenciaDigital


class EvidenciaDigitalRepository:
    def crear(
        self,
        db: Session,
        evidencia: EvidenciaDigital,
    ) -> EvidenciaDigital:
        db.add(evidencia)
        db.flush()
        db.refresh(evidencia)

        return evidencia

    def obtener_ultima_documental_anterior(
        self,
        db: Session,
        publicacion_id: UUID,
        ejecucion_actual_id: UUID,
    ) -> EvidenciaDigital | None:
        """
        Obtiene la evidencia documental más reciente de un
        corte anterior de la misma Observación Digital.

        No modifica registros ni compara contenidos.
        """
        ejecucion_actual = db.get(
            EjecucionObservacionDigital,
            ejecucion_actual_id,
        )

        if ejecucion_actual is None:
            raise ValueError("La ejecución actual no existe.")

        stmt = (
            select(EvidenciaDigital)
            .join(
                EjecucionObservacionDigital,
                EvidenciaDigital.ejecucion_id
                == EjecucionObservacionDigital.id,
            )
            .where(
                EvidenciaDigital.publicacion_id == publicacion_id,
                EvidenciaDigital.tipo == "DOCUMENTO_WEB",
                EjecucionObservacionDigital.observacion_digital_id
                == ejecucion_actual.observacion_digital_id,
                EjecucionObservacionDigital.numero_corte
                < ejecucion_actual.numero_corte,
                EjecucionObservacionDigital.estado.in_(
                    ["FINALIZADA", "PARCIAL"]
                ),
            )
            .order_by(
                EjecucionObservacionDigital.numero_corte.desc(),
                EvidenciaDigital.incorporado_en.desc(),
                EvidenciaDigital.id.desc(),
            )
            .limit(1)
        )

        return db.scalar(stmt)