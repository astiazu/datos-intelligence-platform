# app\repositories\investigacion_repository.py
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.investigacion import Investigacion


class InvestigacionRepository:

    # ============================================
    # LISTADOS
    # ============================================

    def listar(self, db: Session) -> list[Investigacion]:
        stmt = (
            select(Investigacion)
            .where(Investigacion.activo.is_(True))
            .order_by(Investigacion.creado_en.desc())
        )

        return list(db.scalars(stmt).all())

    def listar_por_proyecto(
        self,
        db: Session,
        proyecto_id: UUID,
    ) -> list[Investigacion]:

        stmt = (
            select(Investigacion)
            .where(
                Investigacion.proyecto_id == proyecto_id,
                Investigacion.activo.is_(True),
            )
            .order_by(Investigacion.creado_en.desc())
        )

        return list(db.scalars(stmt).all())

    def listar_por_estado(
        self,
        db: Session,
        estado,
    ) -> list[Investigacion]:

        stmt = (
            select(Investigacion)
            .where(
                Investigacion.estado == estado,
                Investigacion.activo.is_(True),
            )
            .order_by(Investigacion.creado_en.desc())
        )

        return list(db.scalars(stmt).all())

    # ============================================
    # OBTENER
    # ============================================

    def obtener_por_id(
        self,
        db: Session,
        investigacion_id: UUID,
    ) -> Investigacion | None:

        stmt = select(Investigacion).where(
            Investigacion.id == investigacion_id
        )

        return db.scalar(stmt)

    def obtener_por_nombre(
        self,
        db: Session,
        proyecto_id: UUID,
        nombre: str,
    ) -> Investigacion | None:

        stmt = select(Investigacion).where(
            Investigacion.proyecto_id == proyecto_id,
            Investigacion.nombre == nombre,
        )

        return db.scalar(stmt)

    # ============================================
    # CREAR
    # ============================================

    def crear(
        self,
        db: Session,
        investigacion: Investigacion,
    ) -> Investigacion:

        db.add(investigacion)
        db.commit()
        db.refresh(investigacion)

        return investigacion

    # ============================================
    # GUARDAR
    # ============================================

    def guardar(
        self,
        db: Session,
        investigacion: Investigacion,
    ) -> Investigacion:

        db.add(investigacion)
        db.commit()
        db.refresh(investigacion)

        return investigacion