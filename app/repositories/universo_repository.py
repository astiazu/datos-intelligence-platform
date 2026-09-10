# app/repositories/universo_repository.py
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.universo import UniversoMiembro, UniversoSnapshot


class UniversoRepository:
    def listar(self, db: Session) -> list[UniversoSnapshot]:
        stmt = (
            select(UniversoSnapshot)
            .where(UniversoSnapshot.activo.is_(True))
            .order_by(
                UniversoSnapshot.investigacion_id,
                UniversoSnapshot.version.desc(),
            )
        )

        return list(db.scalars(stmt).all())

    def listar_por_investigacion(
        self,
        db: Session,
        investigacion_id: UUID,
    ) -> list[UniversoSnapshot]:
        stmt = (
            select(UniversoSnapshot)
            .where(
                UniversoSnapshot.investigacion_id == investigacion_id,
                UniversoSnapshot.activo.is_(True),
            )
            .order_by(UniversoSnapshot.version.desc())
        )

        return list(db.scalars(stmt).all())

    def obtener_por_id(
        self,
        db: Session,
        universo_id: UUID,
    ) -> UniversoSnapshot | None:
        return db.get(UniversoSnapshot, universo_id)

    def obtener_ultima_version(
        self,
        db: Session,
        investigacion_id: UUID,
    ) -> int | None:
        stmt = select(
            func.max(UniversoSnapshot.version)
        ).where(
            UniversoSnapshot.investigacion_id == investigacion_id
        )

        return db.scalar(stmt)

    def crear(
        self,
        db: Session,
        universo: UniversoSnapshot,
    ) -> UniversoSnapshot:
        db.add(universo)
        db.commit()
        db.refresh(universo)

        return universo

    def guardar(
        self,
        db: Session,
        universo: UniversoSnapshot,
    ) -> UniversoSnapshot:
        db.add(universo)
        db.commit()
        db.refresh(universo)

        return universo

    def listar_miembros(
        self,
        db: Session,
        universo_id: UUID,
    ) -> list[UniversoMiembro]:
        stmt = (
            select(UniversoMiembro)
            .where(
                UniversoMiembro.universo_id == universo_id
            )
            .order_by(UniversoMiembro.creado_en)
        )

        return list(db.scalars(stmt).all())

    def obtener_miembro(
        self,
        db: Session,
        universo_id: UUID,
        contacto_id: UUID,
    ) -> UniversoMiembro | None:
        stmt = select(UniversoMiembro).where(
            UniversoMiembro.universo_id == universo_id,
            UniversoMiembro.contacto_id == contacto_id,
        )

        return db.scalar(stmt)

    def agregar_miembro(
        self,
        db: Session,
        miembro: UniversoMiembro,
    ) -> UniversoMiembro:
        db.add(miembro)
        db.commit()
        db.refresh(miembro)

        return miembro