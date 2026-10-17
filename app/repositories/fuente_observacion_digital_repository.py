# app/repositories/fuente_observacion_digital_repository.py

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.fuente_observacion_digital import (
    FuenteObservacionDigital,
)


class FuenteObservacionDigitalRepository:
    def listar_por_ejecucion(
        self,
        db: Session,
        ejecucion_id: UUID,
    ) -> list[FuenteObservacionDigital]:
        statement = (
            select(FuenteObservacionDigital)
            .where(
                FuenteObservacionDigital.ejecucion_id
                == ejecucion_id
            )
            .order_by(
                FuenteObservacionDigital.creado_en.asc()
            )
        )

        return list(
            db.scalars(statement).all()
        )

    def crear(
        self,
        db: Session,
        fuente: FuenteObservacionDigital,
    ) -> FuenteObservacionDigital:
        db.add(fuente)
        db.flush()
        db.refresh(fuente)

        return fuente

