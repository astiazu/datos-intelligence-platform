# app/repositories/actor_fuente_repository.py

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.actor_fuente import ActorFuente


class ActorFuenteRepository:

    def listar_por_fuente(
        self,
        db: Session,
        fuente_id: UUID,
    ) -> list[ActorFuente]:

        stmt = (
            select(ActorFuente)
            .where(ActorFuente.fuente_id == fuente_id)
            .order_by(ActorFuente.nombre_visible)
        )

        return list(db.scalars(stmt).all())

    def obtener_por_id(
        self,
        db: Session,
        actor_id: UUID,
    ) -> ActorFuente | None:

        return db.get(
            ActorFuente,
            actor_id,
        )

    def obtener_por_id_externo(
        self,
        db: Session,
        fuente_id: UUID,
        id_externo: str,
    ) -> ActorFuente | None:

        stmt = select(ActorFuente).where(
            ActorFuente.fuente_id == fuente_id,
            ActorFuente.id_externo == id_externo,
        )

        return db.scalar(stmt)

    def obtener_por_clave_normalizada(
        self,
        db: Session,
        fuente_id: UUID,
        clave_normalizada: str,
    ) -> ActorFuente | None:

        stmt = select(ActorFuente).where(
            ActorFuente.fuente_id == fuente_id,
            ActorFuente.clave_normalizada == clave_normalizada,
        )

        return db.scalar(stmt)

    def agregar(
        self,
        db: Session,
        actor: ActorFuente,
    ) -> ActorFuente:

        db.add(actor)
        db.flush()

        return actor
    
    def crear(
        self,
        db: Session,
        actor: ActorFuente,
    ) -> ActorFuente:

        db.add(actor)
        db.commit()
        db.refresh(actor)

        return actor

    def guardar(
        self,
        db: Session,
        actor: ActorFuente,
    ) -> ActorFuente:

        db.add(actor)
        db.commit()
        db.refresh(actor)

        return actor


