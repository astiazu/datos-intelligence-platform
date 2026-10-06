# app/repositories/investigacion_contexto_repository.py

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.investigacion_contexto import InvestigacionContexto


class InvestigacionContextoRepository:

    def listar_por_investigacion(
        self,
        db: Session,
        investigacion_id: UUID,
    ) -> list[InvestigacionContexto]:

        stmt = (
            select(InvestigacionContexto)
            .where(
                InvestigacionContexto.investigacion_id
                == investigacion_id
            )
            .order_by(
                InvestigacionContexto.creado_en.asc()
            )
        )

        return list(
            db.scalars(stmt).all()
        )

    def listar_por_contexto(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> list[InvestigacionContexto]:

        stmt = (
            select(InvestigacionContexto)
            .where(
                InvestigacionContexto.contexto_id
                == contexto_id
            )
            .order_by(
                InvestigacionContexto.creado_en.asc()
            )
        )

        return list(
            db.scalars(stmt).all()
        )

    def obtener(
        self,
        db: Session,
        investigacion_id: UUID,
        contexto_id: UUID,
    ) -> InvestigacionContexto | None:

        stmt = select(
            InvestigacionContexto
        ).where(
            InvestigacionContexto.investigacion_id
            == investigacion_id,
            InvestigacionContexto.contexto_id
            == contexto_id,
        )

        return db.scalar(stmt)

    def crear(
        self,
        db: Session,
        relacion: InvestigacionContexto,
    ) -> InvestigacionContexto:

        db.add(relacion)
        db.commit()
        db.refresh(relacion)

        return relacion

    def guardar(
        self,
        db: Session,
        relacion: InvestigacionContexto,
    ) -> InvestigacionContexto:

        db.add(relacion)
        db.commit()
        db.refresh(relacion)

        return relacion

    def eliminar(
        self,
        db: Session,
        relacion: InvestigacionContexto,
    ) -> None:

        db.delete(relacion)
        db.commit()