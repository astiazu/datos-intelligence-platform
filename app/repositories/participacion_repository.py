# app/repositories/participacion_repository.py
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import EstadoParticipacion
from app.models.participacion import Participacion


class ParticipacionRepository:

    @staticmethod
    def listar(db: Session) -> list[Participacion]:
        stmt = (
            select(Participacion)
            .where(Participacion.activo.is_(True))
            .order_by(Participacion.creado_en.desc())
        )
        return list(db.scalars(stmt).all())

    @staticmethod
    def listar_por_campana(
        db: Session,
        campana_id: UUID,
    ) -> list[Participacion]:
        stmt = (
            select(Participacion)
            .where(
                Participacion.campana_id == campana_id,
                Participacion.activo.is_(True),
            )
            .order_by(Participacion.creado_en.asc())
        )
        return list(db.scalars(stmt).all())

    @staticmethod
    def listar_por_estado(
        db: Session,
        estado: EstadoParticipacion,
    ) -> list[Participacion]:
        stmt = (
            select(Participacion)
            .where(
                Participacion.estado == estado,
                Participacion.activo.is_(True),
            )
            .order_by(Participacion.creado_en.asc())
        )
        return list(db.scalars(stmt).all())

    @staticmethod
    def listar_por_campana_y_estado(
        db: Session,
        campana_id: UUID,
        estado: EstadoParticipacion,
    ) -> list[Participacion]:
        stmt = (
            select(Participacion)
            .where(
                Participacion.campana_id == campana_id,
                Participacion.estado == estado,
                Participacion.activo.is_(True),
            )
            .order_by(Participacion.creado_en.asc())
        )
        return list(db.scalars(stmt).all())

    @staticmethod
    def obtener_por_id(
        db: Session,
        participacion_id: UUID,
    ) -> Participacion | None:
        return db.get(Participacion, participacion_id)

    @staticmethod
    def obtener_por_campana_y_miembro(
        db: Session,
        campana_id: UUID,
        muestra_miembro_id: UUID,
    ) -> Participacion | None:
        stmt = select(Participacion).where(
            Participacion.campana_id == campana_id,
            Participacion.muestra_miembro_id == muestra_miembro_id,
        )
        return db.scalar(stmt)

    @staticmethod
    def crear(
        db: Session,
        participacion: Participacion,
    ) -> Participacion:
        db.add(participacion)
        db.commit()
        db.refresh(participacion)
        return participacion

    @staticmethod
    def guardar(
        db: Session,
        participacion: Participacion,
    ) -> Participacion:
        db.add(participacion)
        db.commit()
        db.refresh(participacion)
        return participacion