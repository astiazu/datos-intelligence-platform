# .\app\repositories\escucha_contexto_repository.py

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.escucha_contexto import EscuchaContexto


class EscuchaContextoRepository:

    def listar_por_escucha(
        self,
        db: Session,
        escucha_id: UUID,
    ) -> list[EscuchaContexto]:

        stmt = (
            select(EscuchaContexto)
            .where(
                EscuchaContexto.escucha_id
                == escucha_id
            )
            .order_by(
                EscuchaContexto.creado_en.asc()
            )
        )

        return list(
            db.scalars(stmt).all()
        )

    def listar_por_contexto(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> list[EscuchaContexto]:

        stmt = (
            select(EscuchaContexto)
            .where(
                EscuchaContexto.contexto_id
                == contexto_id
            )
            .order_by(
                EscuchaContexto.creado_en.asc()
            )
        )

        return list(
            db.scalars(stmt).all()
        )

    def obtener(
        self,
        db: Session,
        escucha_id: UUID,
        contexto_id: UUID,
    ) -> EscuchaContexto | None:

        stmt = select(
            EscuchaContexto
        ).where(
            EscuchaContexto.escucha_id
            == escucha_id,
            EscuchaContexto.contexto_id
            == contexto_id,
        )

        return db.scalar(stmt)

    def crear(
        self,
        db: Session,
        relacion: EscuchaContexto,
    ) -> EscuchaContexto:

        db.add(relacion)
        db.commit()
        db.refresh(relacion)

        return relacion

    def guardar(
        self,
        db: Session,
        relacion: EscuchaContexto,
    ) -> EscuchaContexto:

        db.add(relacion)
        db.commit()
        db.refresh(relacion)

        return relacion

    def eliminar(
        self,
        db: Session,
        relacion: EscuchaContexto,
    ) -> None:

        db.delete(relacion)
        db.commit()