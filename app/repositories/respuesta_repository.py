# app/repositories/respuesta_repository.py
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.respuesta import Respuesta, RespuestaOpcion


class RespuestaRepository:

    @staticmethod
    def listar(db: Session) -> list[Respuesta]:
        stmt = (
            select(Respuesta)
            .options(selectinload(Respuesta.opciones))
            .order_by(Respuesta.creado_en.asc())
        )
        return list(db.scalars(stmt).all())

    @staticmethod
    def listar_por_participacion(
        db: Session,
        participacion_id: UUID,
    ) -> list[Respuesta]:
        stmt = (
            select(Respuesta)
            .where(
                Respuesta.participacion_id == participacion_id,
            )
            .options(selectinload(Respuesta.opciones))
            .order_by(Respuesta.creado_en.asc())
        )
        return list(db.scalars(stmt).all())

    @staticmethod
    def listar_por_pregunta(
        db: Session,
        pregunta_id: UUID,
    ) -> list[Respuesta]:
        stmt = (
            select(Respuesta)
            .where(
                Respuesta.pregunta_id == pregunta_id,
            )
            .options(selectinload(Respuesta.opciones))
            .order_by(Respuesta.creado_en.asc())
        )
        return list(db.scalars(stmt).all())

    @staticmethod
    def obtener_por_id(
        db: Session,
        respuesta_id: UUID,
    ) -> Respuesta | None:
        stmt = (
            select(Respuesta)
            .where(Respuesta.id == respuesta_id)
            .options(selectinload(Respuesta.opciones))
        )
        return db.scalar(stmt)

    @staticmethod
    def obtener_por_participacion_y_pregunta(
        db: Session,
        participacion_id: UUID,
        pregunta_id: UUID,
    ) -> Respuesta | None:
        stmt = (
            select(Respuesta)
            .where(
                Respuesta.participacion_id == participacion_id,
                Respuesta.pregunta_id == pregunta_id,
            )
            .options(selectinload(Respuesta.opciones))
        )
        return db.scalar(stmt)

    @staticmethod
    def crear(
        db: Session,
        respuesta: Respuesta,
    ) -> Respuesta:
        db.add(respuesta)
        db.commit()
        db.refresh(respuesta)
        return respuesta

    @staticmethod
    def guardar(
        db: Session,
        respuesta: Respuesta,
    ) -> Respuesta:
        db.add(respuesta)
        db.commit()
        db.refresh(respuesta)
        return respuesta

    @staticmethod
    def reemplazar_opciones(
        db: Session,
        respuesta: Respuesta,
        opcion_ids: list[UUID],
    ) -> Respuesta:

        # La relación tiene cascade="all, delete-orphan".
        # Al reemplazar la colección, SQLAlchemy elimina las
        # asociaciones anteriores y crea las nuevas.
        respuesta.opciones = [
            RespuestaOpcion(
                opcion_id=opcion_id,
            )
            for opcion_id in opcion_ids
        ]

        db.add(respuesta)
        db.commit()
        db.refresh(respuesta)

        return respuesta