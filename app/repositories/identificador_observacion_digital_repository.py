# app\repositories\identificador_observacion_digital_repository.py

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.identificador_observacion_digital import (
    IdentificadorObservacionDigital,
)


class IdentificadorObservacionDigitalRepository:

    def obtener_por_id(
        self,
        db: Session,
        identificador_id: UUID,
    ) -> IdentificadorObservacionDigital | None:

        return db.get(
            IdentificadorObservacionDigital,
            identificador_id,
        )

    def listar_por_observacion(
        self,
        db: Session,
        observacion_digital_id: UUID,
    ) -> list[IdentificadorObservacionDigital]:

        stmt = (
            select(IdentificadorObservacionDigital)
            .where(
                IdentificadorObservacionDigital.observacion_digital_id
                == observacion_digital_id
            )
            .order_by(
                IdentificadorObservacionDigital.creado_en.asc()
            )
        )

        return list(
            db.scalars(stmt).all()
        )

    def listar_activos_por_observacion(
        self,
        db: Session,
        observacion_digital_id: UUID,
    ) -> list[IdentificadorObservacionDigital]:

        stmt = (
            select(IdentificadorObservacionDigital)
            .where(
                IdentificadorObservacionDigital.observacion_digital_id
                == observacion_digital_id,
                IdentificadorObservacionDigital.activo.is_(True),
            )
            .order_by(
                IdentificadorObservacionDigital.creado_en.asc()
            )
        )

        return list(
            db.scalars(stmt).all()
        )

    def crear(
        self,
        db: Session,
        identificador: IdentificadorObservacionDigital,
    ) -> IdentificadorObservacionDigital:

        db.add(identificador)
        db.commit()
        db.refresh(identificador)

        return identificador

    def guardar(
        self,
        db: Session,
        identificador: IdentificadorObservacionDigital,
    ) -> IdentificadorObservacionDigital:

        db.add(identificador)
        db.commit()
        db.refresh(identificador)

        return identificador