from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.snapshot_metrica_publicacion_digital import SnapshotMetricaPublicacionDigital


class SnapshotMetricaPublicacionDigitalRepository:
    def obtener_por_identidad(self, db: Session, adquisicion_id: UUID,
                              publicacion_id: UUID, identidad: str):
        return db.scalar(select(SnapshotMetricaPublicacionDigital).where(
            SnapshotMetricaPublicacionDigital.adquisicion_id == adquisicion_id,
            SnapshotMetricaPublicacionDigital.publicacion_id == publicacion_id,
            SnapshotMetricaPublicacionDigital.identidad_lectura == identidad,
        ))

    def listar_publicacion(self, db: Session, observacion_id: UUID, publicacion_id: UUID):
        stmt = (select(SnapshotMetricaPublicacionDigital)
                .where(SnapshotMetricaPublicacionDigital.observacion_digital_id == observacion_id,
                       SnapshotMetricaPublicacionDigital.publicacion_id == publicacion_id)
                .order_by(SnapshotMetricaPublicacionDigital.fecha_observada,
                          SnapshotMetricaPublicacionDigital.registrada_en,
                          SnapshotMetricaPublicacionDigital.id))
        return list(db.scalars(stmt).all())

    def listar_adquisicion(self, db: Session, observacion_id: UUID, adquisicion_id: UUID):
        stmt = (select(SnapshotMetricaPublicacionDigital)
                .where(SnapshotMetricaPublicacionDigital.observacion_digital_id == observacion_id,
                       SnapshotMetricaPublicacionDigital.adquisicion_id == adquisicion_id)
                .order_by(SnapshotMetricaPublicacionDigital.registrada_en,
                          SnapshotMetricaPublicacionDigital.id))
        return list(db.scalars(stmt).all())

    def crear(self, db: Session, snapshot: SnapshotMetricaPublicacionDigital):
        db.add(snapshot)
        db.flush()
        return snapshot
