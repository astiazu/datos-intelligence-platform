"""Consulta de solo lectura de métricas históricas de una observación."""
from __future__ import annotations
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.ejecucion_observacion_digital import EjecucionObservacionDigital as E
from app.models.metrica_publicacion_digital import MetricaPublicacionDigital as M
from app.models.publicacion_digital_observada import PublicacionDigitalObservada as P


class HistoricoMetricasObservacionDigitalRepository:
    def listar(self, db: Session, observacion_digital_id: UUID, publicacion_id: UUID | None = None):
        # La unión por observación impide mezclar publicaciones/cortes de otras entidades.
        stmt = (
            select(P.id, P.url_canonica, E.id, E.numero_corte, E.estado,
                   M.observado_en, M.reacciones, M.comentarios_informados,
                   M.compartidos, M.vistas)
            .join(M, M.publicacion_id == P.id)
            .join(E, E.id == M.ejecucion_id)
            .where(P.observacion_digital_id == observacion_digital_id,
                   E.observacion_digital_id == observacion_digital_id)
            .order_by(P.id, E.numero_corte, M.observado_en, M.id)
        )
        if publicacion_id is not None:
            stmt = stmt.where(P.id == publicacion_id)
        return db.execute(stmt).all()
