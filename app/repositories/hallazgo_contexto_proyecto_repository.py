# app\repositories\hallazgo_contexto_proyecto_repository.py

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.hallazgo_contexto_proyecto import (
    HallazgoContextoProyecto,
)


class HallazgoContextoProyectoRepository:

    def obtener_por_id(
        self,
        db: Session,
        hallazgo_id: UUID,
    ) -> HallazgoContextoProyecto | None:

        stmt = (
            select(HallazgoContextoProyecto)
            .options(
                selectinload(
                    HallazgoContextoProyecto.fuentes
                )
            )
            .where(
                HallazgoContextoProyecto.id
                == hallazgo_id
            )
        )

        return db.scalar(stmt)

    def listar_por_contexto(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> list[HallazgoContextoProyecto]:

        stmt = (
            select(HallazgoContextoProyecto)
            .options(
                selectinload(
                    HallazgoContextoProyecto.fuentes
                )
            )
            .where(
                HallazgoContextoProyecto.contexto_id
                == contexto_id
            )
            .order_by(
                HallazgoContextoProyecto.creado_en.asc()
            )
        )

        return list(
            db.scalars(stmt).all()
        )

    def crear(
        self,
        db: Session,
        hallazgo: HallazgoContextoProyecto,
    ) -> HallazgoContextoProyecto:

        db.add(hallazgo)
        db.commit()

        return self.obtener_por_id(
            db,
            hallazgo.id,
        )