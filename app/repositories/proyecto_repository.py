from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.proyecto import Proyecto


class ProyectoRepository:

    def listar(
        self,
        db: Session,
    ) -> list[Proyecto]:

        stmt = (
            select(Proyecto)
            .order_by(Proyecto.nombre)
        )

        return list(
            db.scalars(stmt).all()
        )

    def listar_por_cliente(
        self,
        db: Session,
        cliente_id: UUID,
    ) -> list[Proyecto]:

        stmt = (
            select(Proyecto)
            .where(
                Proyecto.cliente_id == cliente_id
            )
            .order_by(Proyecto.nombre)
        )

        return list(
            db.scalars(stmt).all()
        )

    def obtener_por_id(
        self,
        db: Session,
        proyecto_id: UUID,
    ) -> Proyecto | None:

        return db.get(
            Proyecto,
            proyecto_id,
        )

    def obtener_por_nombre_y_cliente(
        self,
        db: Session,
        cliente_id: UUID,
        nombre: str,
    ) -> Proyecto | None:

        stmt = select(Proyecto).where(
            Proyecto.cliente_id == cliente_id,
            Proyecto.nombre == nombre,
        )

        return db.scalar(stmt)

    def crear(
        self,
        db: Session,
        proyecto: Proyecto,
    ) -> Proyecto:

        db.add(proyecto)
        db.commit()
        db.refresh(proyecto)

        return proyecto

    def guardar(
        self,
        db: Session,
        proyecto: Proyecto,
    ) -> Proyecto:

        db.add(proyecto)
        db.commit()
        db.refresh(proyecto)

        return proyecto