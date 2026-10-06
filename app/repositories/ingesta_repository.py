# app/repositories/ingesta_repository.py

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ingesta import Ingesta


class IngestaRepository:

    def listar_por_contexto(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> list[Ingesta]:

        stmt = (
            select(Ingesta)
            .where(Ingesta.contexto_id == contexto_id)
            .order_by(Ingesta.fecha_captura.desc())
        )

        return list(
            db.scalars(stmt).all()
        )

    def obtener_por_id(
        self,
        db: Session,
        ingesta_id: UUID,
    ) -> Ingesta | None:

        return db.get(
            Ingesta,
            ingesta_id,
        )

    def obtener_por_hash(
        self,
        db: Session,
        contexto_id: UUID,
        archivo_hash: str,
    ) -> Ingesta | None:

        stmt = select(Ingesta).where(
            Ingesta.contexto_id == contexto_id,
            Ingesta.archivo_hash == archivo_hash,
        )

        return db.scalar(stmt)

    def crear(
        self,
        db: Session,
        ingesta: Ingesta,
    ) -> Ingesta:

        db.add(ingesta)
        db.commit()
        db.refresh(ingesta)

        return ingesta

    def guardar(
        self,
        db: Session,
        ingesta: Ingesta,
    ) -> Ingesta:

        db.add(ingesta)
        db.commit()
        db.refresh(ingesta)

        return ingesta
    
    def eliminar(
        self,
        db: Session,
        ingesta: Ingesta,
    ) -> None:

        db.delete(ingesta)
        db.commit()    