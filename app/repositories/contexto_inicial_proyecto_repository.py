# app\repositories\contexto_inicial_proyecto_repository.py

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.contexto_inicial_proyecto import (
    ContextoInicialProyecto,
)


class ContextoInicialProyectoRepository:

    def obtener_por_id(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> ContextoInicialProyecto | None:

        return db.get(
            ContextoInicialProyecto,
            contexto_id,
        )

    def obtener_actual_por_proyecto(
        self,
        db: Session,
        proyecto_id: UUID,
    ) -> ContextoInicialProyecto | None:

        stmt = (
            select(ContextoInicialProyecto)
            .where(
                ContextoInicialProyecto.proyecto_id
                == proyecto_id
            )
            .order_by(
                ContextoInicialProyecto.creado_en.desc()
            )
            .limit(1)
        )

        return db.scalar(stmt)

    def crear(
        self,
        db: Session,
        contexto: ContextoInicialProyecto,
    ) -> ContextoInicialProyecto:

        db.add(contexto)
        db.commit()
        db.refresh(contexto)

        return contexto

    def guardar(
        self,
        db: Session,
        contexto: ContextoInicialProyecto,
    ) -> ContextoInicialProyecto:

        db.add(contexto)
        db.commit()
        db.refresh(contexto)

        return contexto