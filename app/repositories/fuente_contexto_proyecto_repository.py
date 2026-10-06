# app\repositories\fuente_contexto_proyecto_repository.py

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.fuente_contexto_proyecto import (
    FuenteContextoProyecto,
)


class FuenteContextoProyectoRepository:

    def obtener_por_id(
        self,
        db: Session,
        fuente_id: UUID,
    ) -> FuenteContextoProyecto | None:

        return db.get(
            FuenteContextoProyecto,
            fuente_id,
        )

    def listar_por_contexto(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> list[FuenteContextoProyecto]:

        stmt = (
            select(FuenteContextoProyecto)
            .where(
                FuenteContextoProyecto.contexto_id
                == contexto_id
            )
            .order_by(
                FuenteContextoProyecto.consultado_en.asc()
            )
        )

        return list(
            db.scalars(stmt).all()
        )

    def crear(
        self,
        db: Session,
        fuente: FuenteContextoProyecto,
    ) -> FuenteContextoProyecto:

        db.add(fuente)
        db.commit()
        db.refresh(fuente)

        return fuente