# app\repositories\pregunta_repository.py
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.encuesta import Pregunta, PreguntaOpcion


class PreguntaRepository:
    def listar_por_encuesta(
        self,
        db: Session,
        encuesta_id: UUID,
    ) -> list[Pregunta]:
        stmt = (
            select(Pregunta)
            .where(
                Pregunta.encuesta_id == encuesta_id,
                # Pregunta.activo.is_(True), las muestro todas, para activar/desactivar si hace falta
            )
            .order_by(Pregunta.orden.asc())
        )
        return list(db.scalars(stmt).all())

    def obtener_por_id(
        self,
        db: Session,
        pregunta_id: UUID,
    ) -> Pregunta | None:
        return db.get(Pregunta, pregunta_id)

    def crear(
        self,
        db: Session,
        pregunta: Pregunta,
    ) -> Pregunta:
        db.add(pregunta)
        db.commit()
        db.refresh(pregunta)
        return pregunta

    def guardar(
        self,
        db: Session,
        pregunta: Pregunta,
    ) -> Pregunta:
        db.add(pregunta)
        db.commit()
        db.refresh(pregunta)
        return pregunta

    def listar_opciones(
        self,
        db: Session,
        pregunta_id: UUID,
    ) -> list[PreguntaOpcion]:
        stmt = (
            select(PreguntaOpcion)
            .where(
                PreguntaOpcion.pregunta_id == pregunta_id,
                PreguntaOpcion.activo.is_(True),
            )
            .order_by(PreguntaOpcion.orden.asc())
        )
        return list(db.scalars(stmt).all())

    def listar_opciones_incluyendo_inactivas(
        self,
        db: Session,
        pregunta_id: UUID,
    ) -> list[PreguntaOpcion]:
        stmt = (
            select(PreguntaOpcion)
            .where(
                PreguntaOpcion.pregunta_id == pregunta_id,
            )
            .order_by(PreguntaOpcion.orden.asc())
        )

        return list(db.scalars(stmt).all())
    
    def obtener_opcion(
        self,
        db: Session,
        opcion_id: UUID,
    ) -> PreguntaOpcion | None:
        return db.get(PreguntaOpcion, opcion_id)

    def agregar_opcion(
        self,
        db: Session,
        opcion: PreguntaOpcion,
    ) -> PreguntaOpcion:
        db.add(opcion)
        db.commit()
        db.refresh(opcion)
        return opcion

    def guardar_opcion(
        self,
        db: Session,
        opcion: PreguntaOpcion,
    ) -> PreguntaOpcion:
        db.add(opcion)
        db.commit()
        db.refresh(opcion)
        return opcion


