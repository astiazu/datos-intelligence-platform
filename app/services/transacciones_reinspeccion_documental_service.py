# app/services/transacciones_reinspeccion_documental_service.py
from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app.core.database import SessionLocal
from app.models.ejecucion_observacion_digital import EjecucionObservacionDigital
from app.models.evidencia_digital import EvidenciaDigital
from app.models.publicacion_digital_observada import PublicacionDigitalObservada
from app.models.intento_reinspeccion_documental import IntentoReinspeccionDocumental
from app.repositories.evidencia_digital_repository import EvidenciaDigitalRepository
from app.repositories.intento_reinspeccion_documental_repository import (
    IntentoReinspeccionDocumentalRepository,
)


class TransaccionesReinspeccionDocumentalService:
    """Confirma cada transición de auditoría en su propia transacción.

    No hace HTTP, comparaciones ni incorporación documental. PostgreSQL debe
    permitir SELECT ... FOR UPDATE. Cada método usa una sesión propia.
    """

    def __init__(self, session_factory: sessionmaker = SessionLocal) -> None:
        self.session_factory = session_factory
        self.intentos = IntentoReinspeccionDocumentalRepository()
        self.evidencias = EvidenciaDigitalRepository()

    def iniciar(self, *, ejecucion_id: UUID, publicacion_id: UUID, url_solicitada: str) -> UUID:
        with self.session_factory() as db:
            try:
                # Serializa la numeración y la admisión de intentos por ejecución.
                ejecucion = db.scalar(
                    select(EjecucionObservacionDigital)
                    .where(EjecucionObservacionDigital.id == ejecucion_id)
                    .with_for_update()
                )
                if ejecucion is None:
                    raise ValueError("La ejecución no existe.")
                if ejecucion.estado != "EN_PROCESO":
                    raise ValueError("La ejecución debe estar EN_PROCESO.")

                activo = db.scalar(
                    select(IntentoReinspeccionDocumental.id)
                    .where(
                        IntentoReinspeccionDocumental.ejecucion_id == ejecucion_id,
                        IntentoReinspeccionDocumental.publicacion_id == publicacion_id,
                        IntentoReinspeccionDocumental.estado == "INICIADO",
                    )
                    .limit(1)
                )
                if activo is not None:
                    raise ValueError("Ya existe un intento INICIADO para esta publicación y corte.")

                ultimo = db.scalar(
                    select(func.max(IntentoReinspeccionDocumental.numero_intento)).where(
                        IntentoReinspeccionDocumental.ejecucion_id == ejecucion_id,
                        IntentoReinspeccionDocumental.publicacion_id == publicacion_id,
                    )
                )
                intento = self.intentos.iniciar(
                    db,
                    ejecucion_id=ejecucion_id,
                    publicacion_id=publicacion_id,
                    numero_intento=(ultimo or 0) + 1,
                    url_solicitada=url_solicitada,
                )
                intento_id = intento.id
                db.commit()
                return intento_id
            except Exception:
                db.rollback()
                raise

    def finalizar(
        self,
        *,
        intento_id: UUID,
        estado: str,
        estado_recuperacion: str,
        estado_comparacion: str = "NO_APLICA",
        evidencia_anterior_id: UUID | None = None,
        url_recuperada: str | None = None,
        hash_anterior: str | None = None,
        hash_actual: str | None = None,
        motivo: str | None = None,
    ) -> None:
        with self.session_factory() as db:
            try:
                # Bloquea el intento para impedir dos finalizaciones concurrentes.
                db.scalar(
                    select(IntentoReinspeccionDocumental.id)
                    .where(IntentoReinspeccionDocumental.id == intento_id)
                    .with_for_update()
                )
                self.intentos.finalizar(
                    db,
                    intento_id=intento_id,
                    estado=estado,
                    estado_recuperacion=estado_recuperacion,
                    estado_comparacion=estado_comparacion,
                    estado_incorporacion="NO_EVALUADA",
                    evidencia_anterior_id=evidencia_anterior_id,
                    url_recuperada=url_recuperada,
                    hash_anterior=hash_anterior,
                    hash_actual=hash_actual,
                    motivo=motivo,
                )
                db.commit()
            except Exception:
                db.rollback()
                raise

    def incorporar_y_finalizar(
        self,
        *,
        intento_id: UUID,
        contenido: str,
        estado_comparacion: str,
        evidencia_anterior_id: UUID | None,
        hash_anterior: str | None,
        hash_actual: str | None,
        url_recuperada: str | None = None,
    ) -> UUID:
        """Inserta evidencia y cierra auditoría en un único commit.

        El HTTP y la comparación deben ocurrir antes de invocar este método.
        No sustituye `finalizar` para los intentos sin recuperación.
        """
        if not isinstance(contenido, str) or not contenido.strip():
            raise ValueError("No se puede incorporar contenido documental vacío.")
        if estado_comparacion not in {"SIN_CAMBIOS", "MODIFICADO", "SIN_BASE_COMPARABLE"}:
            raise ValueError("Estado de comparación inválido para incorporación.")

        with self.session_factory() as db:
            try:
                # El bloqueo de la ejecución coordina incorporaciones concurrentes.
                intento_previo = db.get(IntentoReinspeccionDocumental, intento_id)
                if intento_previo is None:
                    raise ValueError("El intento no existe.")
                ejecucion = db.scalar(
                    select(EjecucionObservacionDigital)
                    .where(EjecucionObservacionDigital.id == intento_previo.ejecucion_id)
                    .with_for_update()
                )
                if ejecucion is None or ejecucion.estado != "EN_PROCESO":
                    raise ValueError("La ejecución debe estar EN_PROCESO.")
                intento = db.scalar(
                    select(IntentoReinspeccionDocumental)
                    .where(IntentoReinspeccionDocumental.id == intento_id)
                    .with_for_update()
                )
                if intento.estado != "INICIADO" or intento.finalizado_en is not None:
                    raise ValueError("El intento ya fue finalizado.")
                publicacion = db.get(PublicacionDigitalObservada, intento.publicacion_id)
                if publicacion is None or publicacion.observacion_digital_id != ejecucion.observacion_digital_id:
                    raise ValueError("La publicación no pertenece a esta observación.")
                if publicacion.plataforma != "WEB_PUBLICA" or publicacion.tipo_publicacion != "DOCUMENTO_WEB":
                    raise ValueError("Solo se admite evidencia documental WEB_PUBLICA.")
                existente = db.scalar(
                    select(EvidenciaDigital.id).where(
                        EvidenciaDigital.publicacion_id == intento.publicacion_id,
                        EvidenciaDigital.ejecucion_id == intento.ejecucion_id,
                        EvidenciaDigital.tipo == "DOCUMENTO_WEB",
                    ).limit(1)
                )
                if existente is not None:
                    raise ValueError("Ya existe evidencia documental en este corte para la publicación.")

                evidencia = self.evidencias.crear(db, EvidenciaDigital(
                    publicacion_id=intento.publicacion_id,
                    ejecucion_id=intento.ejecucion_id,
                    tipo="DOCUMENTO_WEB",
                    contenido=contenido.strip(),
                    origen_adquisicion="WEB_PUBLICA",
                ))
                self.intentos.finalizar(
                    db,
                    intento_id=intento_id,
                    estado="COMPLETADO",
                    estado_recuperacion="RECUPERADA",
                    estado_comparacion=estado_comparacion,
                    estado_incorporacion="INCORPORADA",
                    evidencia_anterior_id=evidencia_anterior_id,
                    evidencia_nueva_id=evidencia.id,
                    url_recuperada=url_recuperada,
                    hash_anterior=hash_anterior,
                    hash_actual=hash_actual,
                )
                evidencia_id = evidencia.id
                db.commit()
                return evidencia_id
            except Exception:
                db.rollback()
                raise
