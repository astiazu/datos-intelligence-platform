# app/repositories/contexto_fuente_repository.py

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.contexto_fuente import ContextoFuente


class ContextoFuenteRepository:

    def listar_por_fuente(
        self,
        db: Session,
        fuente_id: UUID,
    ) -> list[ContextoFuente]:

        stmt = (
            select(ContextoFuente)
            .where(ContextoFuente.fuente_id == fuente_id)
            .order_by(ContextoFuente.creado_en.desc())
        )

        return list(
            db.scalars(stmt).all()
        )

    def obtener_por_id(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> ContextoFuente | None:

        return db.get(
            ContextoFuente,
            contexto_id,
        )

    def obtener_por_id_externo(
        self,
        db: Session,
        fuente_id: UUID,
        id_externo: str,
    ) -> ContextoFuente | None:

        stmt = select(ContextoFuente).where(
            ContextoFuente.fuente_id == fuente_id,
            ContextoFuente.id_externo == id_externo,
        )

        return db.scalar(stmt)

    def obtener_por_url(
        self,
        db: Session,
        fuente_id: UUID,
        url_origen: str,
    ) -> ContextoFuente | None:

        stmt = select(ContextoFuente).where(
            ContextoFuente.fuente_id == fuente_id,
            ContextoFuente.url_origen == url_origen,
        )

        return db.scalar(stmt)

    def crear(
        self,
        db: Session,
        contexto: ContextoFuente,
    ) -> ContextoFuente:

        db.add(contexto)
        db.commit()
        db.refresh(contexto)

        return contexto

    def guardar(
        self,
        db: Session,
        contexto: ContextoFuente,
    ) -> ContextoFuente:

        db.add(contexto)
        db.commit()
        db.refresh(contexto)

        return contexto