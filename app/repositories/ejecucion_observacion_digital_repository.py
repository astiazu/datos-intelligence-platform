# app\repositories\ejecucion_observacion_digital_repository.py

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.ejecucion_observacion_digital import (
    EjecucionObservacionDigital,
)


class EjecucionObservacionDigitalRepository:
    def obtener_por_id(
        self,
        db: Session,
        ejecucion_id: uuid.UUID,
    ) -> EjecucionObservacionDigital | None:
        return db.get(EjecucionObservacionDigital, ejecucion_id)

    def listar_por_observacion(
        self,
        db: Session,
        observacion_digital_id: uuid.UUID,
    ) -> list[EjecucionObservacionDigital]:
        stmt = (
            select(EjecucionObservacionDigital)
            .where(
                EjecucionObservacionDigital.observacion_digital_id
                == observacion_digital_id
            )
            .order_by(EjecucionObservacionDigital.numero_corte.asc())
        )

        return list(db.scalars(stmt).all())

    def obtener_siguiente_numero_corte(
        self,
        db: Session,
        observacion_digital_id: uuid.UUID,
    ) -> int:
        stmt = select(
            func.max(EjecucionObservacionDigital.numero_corte)
        ).where(
            EjecucionObservacionDigital.observacion_digital_id
            == observacion_digital_id
        )

        ultimo_numero = db.scalar(stmt)

        return (ultimo_numero or 0) + 1

    def crear(
        self,
        db: Session,
        ejecucion: EjecucionObservacionDigital,
    ) -> EjecucionObservacionDigital:
        db.add(ejecucion)
        db.commit()
        db.refresh(ejecucion)

        return ejecucion
    