from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.cliente import Cliente


class ClienteRepository:

    def listar(
        self,
        db: Session,
    ) -> list[Cliente]:

        stmt = (
            select(Cliente)
            .order_by(Cliente.nombre)
        )

        return list(
            db.scalars(stmt).all()
        )

    def obtener_por_id(
        self,
        db: Session,
        cliente_id: UUID,
    ) -> Cliente | None:

        return db.get(
            Cliente,
            cliente_id,
        )

    def obtener_por_nombre(
        self,
        db: Session,
        nombre: str,
    ) -> Cliente | None:

        stmt = select(Cliente).where(
            Cliente.nombre == nombre
        )

        return db.scalar(stmt)

    def crear(
        self,
        db: Session,
        cliente: Cliente,
    ) -> Cliente:

        db.add(cliente)
        db.commit()
        db.refresh(cliente)

        return cliente

    def guardar(
        self,
        db: Session,
        cliente: Cliente,
    ) -> Cliente:

        db.add(cliente)
        db.commit()
        db.refresh(cliente)

        return cliente