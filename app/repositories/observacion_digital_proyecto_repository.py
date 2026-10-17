# app\repositories\observacion_digital_proyecto_repository.py

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.observacion_digital_proyecto import (
    ObservacionDigitalProyecto,
)


class ObservacionDigitalProyectoRepository:

    def obtener_por_id(
        self,
        db: Session,
        observacion_id: UUID,
    ) -> ObservacionDigitalProyecto | None:

        return db.get(
            ObservacionDigitalProyecto,
            observacion_id,
        )

    def listar_por_proyecto(
        self,
        db: Session,
        proyecto_id: UUID,
    ) -> list[ObservacionDigitalProyecto]:

        stmt = (
            select(ObservacionDigitalProyecto)
            .where(
                ObservacionDigitalProyecto.proyecto_id
                == proyecto_id
            )
            .order_by(
                ObservacionDigitalProyecto.creado_en.asc()
            )
        )

        return list(
            db.scalars(stmt).all()
        )

    def crear(
        self,
        db: Session,
        observacion: ObservacionDigitalProyecto,
    ) -> ObservacionDigitalProyecto:

        db.add(observacion)
        db.commit()
        db.refresh(observacion)

        return observacion

    def guardar(
        self,
        db: Session,
        observacion: ObservacionDigitalProyecto,
    ) -> ObservacionDigitalProyecto:

        db.add(observacion)
        db.commit()
        db.refresh(observacion)

        return observacion
    