# app/repositories/fuente_repository.py

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.fuente import Fuente


class FuenteRepository:

    def listar_por_cliente(
        self,
        db: Session,
        cliente_id: UUID,
    ) -> list[Fuente]:

        stmt = (
            select(Fuente)
            .where(Fuente.cliente_id == cliente_id)
            .order_by(Fuente.nombre)
        )

        return list(
            db.scalars(stmt).all()
        )

    def obtener_por_id(
        self,
        db: Session,
        fuente_id: UUID,
    ) -> Fuente | None:

        return db.get(
            Fuente,
            fuente_id,
        )

    def obtener_por_nombre_y_cliente(
        self,
        db: Session,
        cliente_id: UUID,
        nombre: str,
    ) -> Fuente | None:

        stmt = select(Fuente).where(
            Fuente.cliente_id == cliente_id,
            Fuente.nombre == nombre,
        )

        return db.scalar(stmt)

    def crear(
        self,
        db: Session,
        fuente: Fuente,
    ) -> Fuente:

        db.add(fuente)
        db.commit()
        db.refresh(fuente)

        return fuente

    def guardar(
        self,
        db: Session,
        fuente: Fuente,
    ) -> Fuente:

        db.add(fuente)
        db.commit()
        db.refresh(fuente)

        return fuente