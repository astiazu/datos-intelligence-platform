# app/repositories/contenido_repository.py

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.contenido import Contenido


class ContenidoRepository:

    def listar_por_ingesta(
        self,
        db: Session,
        ingesta_id: UUID,
    ) -> list[Contenido]:

        stmt = (
            select(Contenido)
            .where(Contenido.ingesta_id == ingesta_id)
            .order_by(Contenido.creado_en)
        )

        return list(db.scalars(stmt).all())

    def listar_por_contexto(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> list[Contenido]:

        stmt = (
            select(Contenido)
            .where(Contenido.contexto_id == contexto_id)
            .order_by(Contenido.creado_en)
        )

        return list(db.scalars(stmt).all())

    def listar_por_actor(
        self,
        db: Session,
        actor_fuente_id: UUID,
    ) -> list[Contenido]:

        stmt = (
            select(Contenido)
            .where(
                Contenido.actor_fuente_id == actor_fuente_id
            )
            .order_by(Contenido.creado_en)
        )

        return list(db.scalars(stmt).all())

    def obtener_por_id(
        self,
        db: Session,
        contenido_id: UUID,
    ) -> Contenido | None:

        return db.get(
            Contenido,
            contenido_id,
        )

    def obtener_por_id_externo(
        self,
        db: Session,
        ingesta_id: UUID,
        id_externo: str,
    ) -> Contenido | None:

        stmt = select(Contenido).where(
            Contenido.ingesta_id == ingesta_id,
            Contenido.id_externo == id_externo,
        )

        return db.scalar(stmt)

    def agregar(
        self,
        db: Session,
        contenido: Contenido,
    ) -> Contenido:

        db.add(contenido)
        db.flush()

        return contenido
    
    def crear(
        self,
        db: Session,
        contenido: Contenido,
    ) -> Contenido:

        db.add(contenido)
        db.commit()
        db.refresh(contenido)

        return contenido

    def guardar(
        self,
        db: Session,
        contenido: Contenido,
    ) -> Contenido:

        db.add(contenido)
        db.commit()
        db.refresh(contenido)

        return contenido