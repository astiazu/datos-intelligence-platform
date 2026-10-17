# app/repositories/intento_reinspeccion_documental_repository.py
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ejecucion_observacion_digital import EjecucionObservacionDigital
from app.models.publicacion_digital_observada import PublicacionDigitalObservada
from app.models.intento_reinspeccion_documental import IntentoReinspeccionDocumental


class IntentoReinspeccionDocumentalRepository:
    """Persistencia de intentos; la transacción y los commits son del servicio."""

    def iniciar(
        self,
        db: Session,
        *,
        ejecucion_id: UUID,
        publicacion_id: UUID,
        numero_intento: int,
        url_solicitada: str,
    ) -> IntentoReinspeccionDocumental:
        if numero_intento < 1:
            raise ValueError("numero_intento debe ser positivo.")
        if not url_solicitada or not url_solicitada.strip():
            raise ValueError("Se requiere url_solicitada.")

        ejecucion = db.get(EjecucionObservacionDigital, ejecucion_id)
        publicacion = db.get(PublicacionDigitalObservada, publicacion_id)
        if ejecucion is None or publicacion is None:
            raise ValueError("Ejecución o publicación inexistente.")
        if ejecucion.estado != "EN_PROCESO":
            raise ValueError("La ejecución debe estar EN_PROCESO.")
        if publicacion.observacion_digital_id != ejecucion.observacion_digital_id:
            raise ValueError("La publicación no pertenece a la observación de la ejecución.")
        if publicacion.url_canonica != url_solicitada:
            raise ValueError("La URL solicitada no coincide con la publicación.")

        intento = IntentoReinspeccionDocumental(
            ejecucion_id=ejecucion_id,
            publicacion_id=publicacion_id,
            numero_intento=numero_intento,
            url_solicitada=url_solicitada,
        )
        db.add(intento)
        db.flush()
        return intento

    def finalizar(
        self,
        db: Session,
        *,
        intento_id: UUID,
        estado: str,
        estado_recuperacion: str,
        estado_comparacion: str = "NO_APLICA",
        estado_incorporacion: str = "NO_EVALUADA",
        evidencia_anterior_id: UUID | None = None,
        evidencia_nueva_id: UUID | None = None,
        url_recuperada: str | None = None,
        hash_anterior: str | None = None,
        hash_actual: str | None = None,
        motivo: str | None = None,
    ) -> IntentoReinspeccionDocumental:
        intento = db.get(IntentoReinspeccionDocumental, intento_id)
        if intento is None:
            raise ValueError("El intento no existe.")
        if intento.estado != "INICIADO" or intento.finalizado_en is not None:
            raise ValueError("Solo puede finalizarse un intento INICIADO.")
        if estado not in {"COMPLETADO", "FALLIDO"}:
            raise ValueError("El estado final debe ser COMPLETADO o FALLIDO.")
        if estado_recuperacion not in {"NO_INTENTADA", "RECUPERADA", "NO_RECUPERABLE"}:
            raise ValueError("Estado de recuperación inválido.")
        if estado_comparacion not in {"NO_APLICA", "SIN_CAMBIOS", "MODIFICADO", "SIN_BASE_COMPARABLE"}:
            raise ValueError("Estado de comparación inválido.")
        if estado_incorporacion not in {"NO_EVALUADA", "INCORPORADA", "NO_INCORPORADA"}:
            raise ValueError("Estado de incorporación inválido.")
        if estado_recuperacion != "RECUPERADA" and estado_comparacion != "NO_APLICA":
            raise ValueError("No se puede comparar sin recuperación.")
        if estado_incorporacion == "INCORPORADA" and evidencia_nueva_id is None:
            raise ValueError("INCORPORADA requiere evidencia_nueva_id.")
        if estado == "COMPLETADO" and estado_recuperacion != "RECUPERADA":
            raise ValueError("COMPLETADO requiere recuperación exitosa.")
        if estado == "FALLIDO" and estado_recuperacion == "RECUPERADA":
            raise ValueError("FALLIDO no puede representar una recuperación exitosa en esta fase.")

        intento.estado = estado
        intento.estado_recuperacion = estado_recuperacion
        intento.estado_comparacion = estado_comparacion
        intento.estado_incorporacion = estado_incorporacion
        intento.evidencia_anterior_id = evidencia_anterior_id
        intento.evidencia_nueva_id = evidencia_nueva_id
        intento.url_recuperada = url_recuperada
        intento.hash_anterior = hash_anterior
        intento.hash_actual = hash_actual
        intento.motivo = motivo
        intento.finalizado_en = datetime.now(timezone.utc)
        db.flush()
        return intento

    def listar_por_publicacion_y_ejecucion(
        self,
        db: Session,
        *,
        publicacion_id: UUID,
        ejecucion_id: UUID,
    ) -> list[IntentoReinspeccionDocumental]:
        stmt = (
            select(IntentoReinspeccionDocumental)
            .where(
                IntentoReinspeccionDocumental.publicacion_id == publicacion_id,
                IntentoReinspeccionDocumental.ejecucion_id == ejecucion_id,
            )
            .order_by(IntentoReinspeccionDocumental.numero_intento.asc())
        )
        return list(db.scalars(stmt).all())

