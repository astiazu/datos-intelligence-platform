# app\repositories\plan_investigacion_contexto_repository.py

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.plan_investigacion_contexto import (
    PlanInvestigacionContexto,
)


class PlanInvestigacionContextoRepository:

    def obtener_por_id(
        self,
        db: Session,
        plan_id: UUID,
    ) -> PlanInvestigacionContexto | None:

        return db.get(
            PlanInvestigacionContexto,
            plan_id,
        )

    def listar_por_contexto(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> list[PlanInvestigacionContexto]:

        stmt = (
            select(PlanInvestigacionContexto)
            .where(
                PlanInvestigacionContexto.contexto_id
                == contexto_id
            )
            .order_by(
                PlanInvestigacionContexto.creado_en.asc()
            )
        )

        return list(
            db.scalars(stmt).all()
        )

    def obtener_actual_por_contexto(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> PlanInvestigacionContexto | None:

        stmt = (
            select(PlanInvestigacionContexto)
            .where(
                PlanInvestigacionContexto.contexto_id
                == contexto_id
            )
            .order_by(
                PlanInvestigacionContexto.creado_en.desc()
            )
            .limit(1)
        )

        return db.scalar(stmt)

    def crear(
        self,
        db: Session,
        plan: PlanInvestigacionContexto,
    ) -> PlanInvestigacionContexto:

        db.add(plan)
        db.commit()
        db.refresh(plan)

        return plan