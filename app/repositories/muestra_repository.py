# app/repositories/muestra_repository.py
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.muestra import Muestra, MuestraMiembro


class MuestraRepository:
    def listar(self, db: Session) -> list[Muestra]:
        stmt = (
            select(Muestra)
            .where(Muestra.activo.is_(True))
            .order_by(
                Muestra.investigacion_id,
                Muestra.version.desc(),
            )
        )

        return list(db.scalars(stmt).all())

    def listar_por_investigacion(
        self,
        db: Session,
        investigacion_id: UUID,
    ) -> list[Muestra]:
        stmt = (
            select(Muestra)
            .where(
                Muestra.investigacion_id == investigacion_id,
                Muestra.activo.is_(True),
            )
            .order_by(Muestra.version.desc())
        )

        return list(db.scalars(stmt).all())

    def listar_por_universo(
        self,
        db: Session,
        universo_id: UUID,
    ) -> list[Muestra]:
        stmt = (
            select(Muestra)
            .where(
                Muestra.universo_id == universo_id,
                Muestra.activo.is_(True),
            )
            .order_by(Muestra.version.desc())
        )

        return list(db.scalars(stmt).all())

    def obtener_por_id(
        self,
        db: Session,
        muestra_id: UUID,
    ) -> Muestra | None:
        return db.get(Muestra, muestra_id)

    def obtener_ultima_version(
        self,
        db: Session,
        investigacion_id: UUID,
    ) -> int | None:
        stmt = select(
            func.max(Muestra.version)
        ).where(
            Muestra.investigacion_id == investigacion_id
        )

        return db.scalar(stmt)

    def crear(
        self,
        db: Session,
        muestra: Muestra,
    ) -> Muestra:
        db.add(muestra)
        db.commit()
        db.refresh(muestra)

        return muestra

    def guardar(
        self,
        db: Session,
        muestra: Muestra,
    ) -> Muestra:
        db.add(muestra)
        db.commit()
        db.refresh(muestra)

        return muestra

    def listar_miembros(
        self,
        db: Session,
        muestra_id: UUID,
    ) -> list[MuestraMiembro]:
        stmt = (
            select(MuestraMiembro)
            .where(
                MuestraMiembro.muestra_id == muestra_id
            )
            .order_by(MuestraMiembro.orden_seleccion)
        )

        return list(db.scalars(stmt).all())

    def obtener_miembro(
        self,
        db: Session,
        muestra_id: UUID,
        contacto_id: UUID,
    ) -> MuestraMiembro | None:
        stmt = select(MuestraMiembro).where(
            MuestraMiembro.muestra_id == muestra_id,
            MuestraMiembro.contacto_id == contacto_id,
        )

        return db.scalar(stmt)

    def agregar_miembro(
        self,
        db: Session,
        miembro: MuestraMiembro,
    ) -> MuestraMiembro:
        db.add(miembro)
        db.commit()
        db.refresh(miembro)

        return miembro