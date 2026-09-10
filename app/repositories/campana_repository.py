# app\repositories\campana_repository.py
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.campana import Campana


class CampanaRepository:

    @staticmethod
    def listar(db: Session) -> list[Campana]:
        stmt = (
            select(Campana)
            .where(Campana.activo.is_(True))
            .order_by(Campana.creado_en.desc())
        )

        return list(
            db.scalars(stmt).all()
        )

    @staticmethod
    def listar_por_investigacion(
        db: Session,
        investigacion_id: UUID,
    ) -> list[Campana]:

        stmt = (
            select(Campana)
            .where(
                Campana.investigacion_id == investigacion_id,
                Campana.activo.is_(True),
            )
            .order_by(Campana.creado_en.desc())
        )

        return list(
            db.scalars(stmt).all()
        )

    @staticmethod
    def listar_por_estado(
        db: Session,
        estado,
    ) -> list[Campana]:

        stmt = (
            select(Campana)
            .where(
                Campana.estado == estado,
                Campana.activo.is_(True),
            )
            .order_by(Campana.creado_en.desc())
        )

        return list(
            db.scalars(stmt).all()
        )

    @staticmethod
    def obtener_por_id(
        db: Session,
        campana_id: UUID,
    ) -> Campana | None:

        return db.get(
            Campana,
            campana_id,
        )

    @staticmethod
    def obtener_por_nombre(
        db: Session,
        investigacion_id: UUID,
        nombre: str,
    ) -> Campana | None:

        stmt = (
            select(Campana)
            .where(
                Campana.investigacion_id == investigacion_id,
                Campana.nombre == nombre,
            )
        )

        return db.scalar(stmt)

    @staticmethod
    def obtener_por_codigo(
        db: Session,
        investigacion_id: UUID,
        codigo: str,
    ) -> Campana | None:

        stmt = (
            select(Campana)
            .where(
                Campana.investigacion_id == investigacion_id,
                Campana.codigo == codigo,
            )
        )

        return db.scalar(stmt)

    @staticmethod
    def crear(
        db: Session,
        campana: Campana,
    ) -> Campana:

        db.add(campana)
        db.commit()
        db.refresh(campana)

        return campana

    @staticmethod
    def guardar(
        db: Session,
        campana: Campana,
    ) -> Campana:

        db.add(campana)
        db.commit()
        db.refresh(campana)

        return campana



