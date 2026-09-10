# app\repositories\encuesta_repository.py

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.encuesta import Encuesta, EncuestaSeccion


class EncuestaRepository:
    def listar(self, db: Session) -> list[Encuesta]:
        stmt = (
            select(Encuesta)
            .where(Encuesta.activo.is_(True))
            .order_by(Encuesta.creado_en.desc())
        )
        return list(db.scalars(stmt).all())

    def listar_por_investigacion(
        self,
        db: Session,
        investigacion_id: UUID,
    ) -> list[Encuesta]:
        stmt = (
            select(Encuesta)
            .where(
                Encuesta.investigacion_id == investigacion_id,
                Encuesta.activo.is_(True),
            )
            .order_by(
                Encuesta.nombre.asc(),
                Encuesta.version.asc(),
            )
        )
        return list(db.scalars(stmt).all())

    def obtener_por_id(
        self,
        db: Session,
        encuesta_id: UUID,
    ) -> Encuesta | None:
        return db.get(Encuesta, encuesta_id)

    def obtener_ultima_version(
        self,
        db: Session,
        investigacion_id: UUID,
        nombre: str,
    ) -> int | None:
        stmt = select(
            func.max(Encuesta.version)
        ).where(
            Encuesta.investigacion_id == investigacion_id,
            Encuesta.nombre == nombre,
        )

        return db.scalar(stmt)

    def crear(
        self,
        db: Session,
        encuesta: Encuesta,
    ) -> Encuesta:
        db.add(encuesta)
        db.commit()
        db.refresh(encuesta)
        return encuesta

    def guardar(
        self,
        db: Session,
        encuesta: Encuesta,
    ) -> Encuesta:
        db.add(encuesta)
        db.commit()
        db.refresh(encuesta)
        return encuesta

    def listar_secciones(
        self,
        db: Session,
        encuesta_id: UUID,
    ) -> list[EncuestaSeccion]:
        stmt = (
            select(EncuestaSeccion)
            .where(
                EncuestaSeccion.encuesta_id == encuesta_id,
                EncuestaSeccion.activo.is_(True),
            )
            .order_by(EncuestaSeccion.orden.asc())
        )
        return list(db.scalars(stmt).all())

    def obtener_seccion(
        self,
        db: Session,
        seccion_id: UUID,
    ) -> EncuestaSeccion | None:
        return db.get(EncuestaSeccion, seccion_id)

    def agregar_seccion(
        self,
        db: Session,
        seccion: EncuestaSeccion,
    ) -> EncuestaSeccion:
        db.add(seccion)
        db.commit()
        db.refresh(seccion)
        return seccion

    def guardar_seccion(
        self,
        db: Session,
        seccion: EncuestaSeccion,
    ) -> EncuestaSeccion:
        db.add(seccion)
        db.commit()
        db.refresh(seccion)
        return seccion


