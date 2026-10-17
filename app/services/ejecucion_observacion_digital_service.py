# app\services\ejecucion_observacion_digital_service.py

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import update
from app.models.fuente_observacion_digital import FuenteObservacionDigital
from app.models.evidencia_digital import EvidenciaDigital

from app.models.ejecucion_observacion_digital import (
    EjecucionObservacionDigital,
)
from app.repositories.ejecucion_observacion_digital_repository import (
    EjecucionObservacionDigitalRepository,
)
from app.repositories.identificador_observacion_digital_repository import (
    IdentificadorObservacionDigitalRepository,
)
from app.repositories.observacion_digital_proyecto_repository import (
    ObservacionDigitalProyectoRepository,
)
from app.schemas.ejecucion_observacion_digital import (
    EjecucionObservacionDigitalCreate,
)


class EjecucionObservacionDigitalService:
    def __init__(self) -> None:
        self.repository = EjecucionObservacionDigitalRepository()
        self.observacion_repository = ObservacionDigitalProyectoRepository()
        self.identificador_repository = (
            IdentificadorObservacionDigitalRepository()
        )

    def listar_por_observacion(
        self,
        db: Session,
        observacion_digital_id: UUID,
    ) -> list[EjecucionObservacionDigital]:
        observacion = self.observacion_repository.obtener_por_id(
            db,
            observacion_digital_id,
        )

        if observacion is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Observación digital no encontrada.",
            )

        return self.repository.listar_por_observacion(
            db,
            observacion_digital_id,
        )

    def obtener_por_id(
        self,
        db: Session,
        ejecucion_id: UUID,
    ) -> EjecucionObservacionDigital:
        ejecucion = self.repository.obtener_por_id(
            db,
            ejecucion_id,
        )

        if ejecucion is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ejecución de observación digital no encontrada.",
            )

        return ejecucion

    def crear(
        self,
        db: Session,
        observacion_digital_id: UUID,
        datos: EjecucionObservacionDigitalCreate,
    ) -> EjecucionObservacionDigital:
        observacion = self.observacion_repository.obtener_por_id(
            db,
            observacion_digital_id,
        )

        if observacion is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Observación digital no encontrada.",
            )

        if datos.fecha_hasta < datos.fecha_desde:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="fecha_hasta no puede ser anterior a fecha_desde.",
            )

        marco = observacion.marco_observacion.strip()

        if not marco:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "La observación digital debe tener un Marco de "
                    "Observación antes de crear una ejecución."
                ),
            )

        identificadores = (
            self.identificador_repository.listar_activos_por_observacion(
                db,
                observacion_digital_id,
            )
        )

        if not identificadores:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "La observación digital debe tener al menos un "
                    "identificador activo antes de crear una ejecución."
                ),
            )

        numero_corte = self.repository.obtener_siguiente_numero_corte(
            db,
            observacion_digital_id,
        )

        marco_snapshot = {
            "marco_observacion": marco,
        }

        identidad_snapshot = [
            {
                "id": str(identificador.id),
                "tipo": identificador.tipo,
                "valor": identificador.valor,
                "plataforma": identificador.plataforma,
                "origen": identificador.origen,
                "confianza": identificador.confianza,
                "verificado": identificador.verificado,
                "activo": identificador.activo,
            }
            for identificador in identificadores
        ]

        ejecucion = EjecucionObservacionDigital(
            observacion_digital_id=observacion_digital_id,
            numero_corte=numero_corte,
            fecha_desde=datos.fecha_desde,
            fecha_hasta=datos.fecha_hasta,
            estado="PENDIENTE",
            marco_snapshot=marco_snapshot,
            identidad_snapshot=identidad_snapshot,
        )

        return self.repository.crear(
            db,
            ejecucion,
        )

    @staticmethod
    def evaluar_cobertura_temporal(
        ejecucion: EjecucionObservacionDigital,
        publicado_en: datetime | None,
    ) -> str:
        """
        Evalúa si una fecha documental pertenece al período
        congelado de la ejecución.

        Retorna:
        - DENTRO_PERIODO
        - FUERA_PERIODO
        - NO_DETERMINABLE
        """

        if publicado_en is None:
            return "NO_DETERMINABLE"

        fecha_desde = ejecucion.fecha_desde
        fecha_hasta = ejecucion.fecha_hasta

        if publicado_en < fecha_desde:
            return "FUERA_PERIODO"

        if publicado_en > fecha_hasta:
            return "FUERA_PERIODO"

        return "DENTRO_PERIODO"
    
    def iniciar(
        self,
        db: Session,
        ejecucion_id: UUID,
    ) -> EjecucionObservacionDigital:
        ejecucion = self.obtener_por_id(
            db,
            ejecucion_id,
        )

        if ejecucion.estado != "PENDIENTE":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sólo puede iniciarse una ejecución "
                    "en estado PENDIENTE."
                ),
            )

        ejecucion.estado = "EN_PROCESO"
        ejecucion.iniciada_en = datetime.now(timezone.utc)

        db.commit()
        db.refresh(ejecucion)

        return ejecucion

    def reintentar(
        self,
        db: Session,
        ejecucion_id: UUID,
    ) -> EjecucionObservacionDigital:

        ejecucion = self.obtener_por_id(db, ejecucion_id)

        if ejecucion.estado != "FALLIDA":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Sólo puede reintentarse una ejecución FALLIDA.",
            )

        fuentes = (
            db.query(FuenteObservacionDigital.id)
            .filter(FuenteObservacionDigital.ejecucion_id == ejecucion_id)
            .first()
        )

        evidencias = (
            db.query(EvidenciaDigital.id)
            .filter(EvidenciaDigital.ejecucion_id == ejecucion_id)
            .first()
        )

        if fuentes or evidencias:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "No se puede reintentar: la ejecución "
                    "ya tiene fuentes o evidencias persistidas."
                ),
            )

        ahora = datetime.now(timezone.utc)

        resultado = db.execute(
            update(EjecucionObservacionDigital)
            .where(
                EjecucionObservacionDigital.id == ejecucion_id,
                EjecucionObservacionDigital.estado == "FALLIDA",
            )
            .values(
                estado="EN_PROCESO",
                iniciada_en=ahora,
                finalizada_en=None,
            )
        )

        if resultado.rowcount != 1:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="La ejecución cambió de estado. No se reintentó.",
            )

        db.commit()
        db.refresh(ejecucion)

        return ejecucion

    def cancelar_inicio(
        self,
        db: Session,
        ejecucion_id: UUID,
    ) -> EjecucionObservacionDigital:
        ejecucion = self.obtener_por_id(
            db,
            ejecucion_id,
        )

        if ejecucion.estado != "EN_PROCESO":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Sólo puede revertirse una ejecución "
                    "en estado EN_PROCESO."
                ),
            )

        ejecucion.estado = "PENDIENTE"
        ejecucion.iniciada_en = None

        db.commit()
        db.refresh(ejecucion)

        return ejecucion