from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.adquisicion_observacion_digital import AdquisicionObservacionDigital


class AdquisicionObservacionDigitalRepository:
    def obtener_por_id(self, db: Session, adquisicion_id: UUID):
        return db.get(AdquisicionObservacionDigital, adquisicion_id)

    def obtener_por_clave(self, db: Session, observacion_id: UUID, clave: str):
        statement = select(AdquisicionObservacionDigital).where(
            AdquisicionObservacionDigital.observacion_digital_id == observacion_id,
            AdquisicionObservacionDigital.clave_idempotencia == clave,
        )
        return db.scalar(statement)

    def listar_por_observacion(
        self, db: Session, observacion_id: UUID
    ) -> list[AdquisicionObservacionDigital]:
        statement = (
            select(AdquisicionObservacionDigital)
            .where(
                AdquisicionObservacionDigital.observacion_digital_id == observacion_id
            )
            .order_by(
                AdquisicionObservacionDigital.registrada_en.asc(),
                AdquisicionObservacionDigital.id.asc(),
            )
        )
        return list(db.scalars(statement).all())

    def crear(self, db: Session, adquisicion: AdquisicionObservacionDigital):
        db.add(adquisicion)
        db.flush()
        return adquisicion
