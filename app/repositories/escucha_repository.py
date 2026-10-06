# app/repositories/escucha_repository.py

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.escucha import Escucha


class EscuchaRepository:

    # ============================================
    # LISTADOS
    # ============================================

    def listar(self, db: Session) -> list[Escucha]:
        stmt = (
            select(Escucha)
            .where(Escucha.activo.is_(True))
            .order_by(Escucha.creado_en.desc())
        )

        return list(db.scalars(stmt).all())

    def listar_por_cliente(
        self,
        db: Session,
        cliente_id: UUID,
    ) -> list[Escucha]:

        stmt = (
            select(Escucha)
            .where(
                Escucha.cliente_id == cliente_id,
                Escucha.activo.is_(True),
            )
            .order_by(Escucha.creado_en.desc())
        )

        return list(db.scalars(stmt).all())

    def listar_por_proyecto(
        self,
        db: Session,
        proyecto_id: UUID,
    ) -> list[Escucha]:

        stmt = (
            select(Escucha)
            .where(
                Escucha.proyecto_id == proyecto_id,
                Escucha.activo.is_(True),
            )
            .order_by(Escucha.creado_en.desc())
        )

        return list(db.scalars(stmt).all())

    # ============================================
    # OBTENER
    # ============================================

    def obtener_por_id(
        self,
        db: Session,
        escucha_id: UUID,
    ) -> Escucha | None:

        stmt = select(Escucha).where(
            Escucha.id == escucha_id
        )

        return db.scalar(stmt)

    def obtener_por_nombre(
        self,
        db: Session,
        cliente_id: UUID,
        nombre: str,
    ) -> Escucha | None:

        stmt = select(Escucha).where(
            Escucha.cliente_id == cliente_id,
            Escucha.nombre == nombre,
        )

        return db.scalar(stmt)

    # ============================================
    # CREAR
    # ============================================

    def crear(
        self,
        db: Session,
        escucha: Escucha,
    ) -> Escucha:

        db.add(escucha)
        db.commit()
        db.refresh(escucha)

        return escucha

    # ============================================
    # GUARDAR
    # ============================================

    def guardar(
        self,
        db: Session,
        escucha: Escucha,
    ) -> Escucha:

        db.add(escucha)
        db.commit()
        db.refresh(escucha)

        return escucha