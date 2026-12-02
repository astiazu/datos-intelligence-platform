import hashlib
import json
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.adquisicion_observacion_digital import AdquisicionObservacionDigital
from app.repositories.adquisicion_observacion_digital_repository import (
    AdquisicionObservacionDigitalRepository,
)
from app.repositories.observacion_digital_proyecto_repository import (
    ObservacionDigitalProyectoRepository,
)
from app.schemas.adquisicion_observacion_digital import (
    AdquisicionObservacionDigitalCreate,
)


class AdquisicionObservacionDigitalService:
    def __init__(self):
        self.repository = AdquisicionObservacionDigitalRepository()
        self.observaciones = ObservacionDigitalProyectoRepository()

    @staticmethod
    def _identidad_estable(datos: AdquisicionObservacionDigitalCreate) -> str:
        if datos.inventario_externo_id and datos.ejecucion_externa_id:
            return json.dumps(
                {
                    "inventario": datos.inventario_externo_id.strip(),
                    "ejecucion": datos.ejecucion_externa_id.strip(),
                },
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
            )
        return datos.identidad_operacion.strip()

    @classmethod
    def _clave_idempotencia(cls, datos: AdquisicionObservacionDigitalCreate) -> tuple[str, str]:
        identidad = cls._identidad_estable(datos)
        identidad_clave = json.dumps(
            {
                "origen": datos.origen.strip().casefold(),
                "fuente": datos.fuente.strip().casefold(),
                "operacion": identidad,
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        clave = hashlib.sha256(identidad_clave.encode("utf-8")).hexdigest()
        return identidad, clave

    @staticmethod
    def _fecha_comparable(valor: datetime | None) -> str | None:
        if valor is None:
            return None
        if valor.tzinfo is None:
            valor = valor.replace(tzinfo=timezone.utc)
        return valor.astimezone(timezone.utc).isoformat()

    @classmethod
    def _coincide(cls, existente, datos, identidad: str) -> bool:
        hashes = {
            nombre.strip(): digest.lower()
            for nombre, digest in (datos.hashes_documentales or {}).items()
        }
        return (
            existente.origen.strip().casefold() == datos.origen.strip().casefold()
            and existente.fuente.strip().casefold() == datos.fuente.strip().casefold()
            and existente.identidad_operacion == identidad
            and existente.inventario_externo_id
            == (datos.inventario_externo_id.strip() if datos.inventario_externo_id else None)
            and existente.ejecucion_externa_id
            == (datos.ejecucion_externa_id.strip() if datos.ejecucion_externa_id else None)
            and existente.periodo_documental_desde == datos.periodo_documental_desde
            and existente.periodo_documental_hasta == datos.periodo_documental_hasta
            and cls._fecha_comparable(existente.fecha_adquisicion)
            == cls._fecha_comparable(datos.fecha_adquisicion)
            and existente.estado_origen == datos.estado_origen
            and existente.referencia_documental == datos.referencia_documental
            and (existente.hashes_documentales or {}) == hashes
            and existente.version_marco == datos.version_marco
            and existente.marco_snapshot == datos.marco_snapshot
        )

    def registrar(
        self,
        db: Session,
        observacion_id: UUID,
        datos: AdquisicionObservacionDigitalCreate,
    ) -> tuple[AdquisicionObservacionDigital, bool]:
        observacion = self.observaciones.obtener_por_id(db, observacion_id)
        if observacion is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Observación digital no encontrada.",
            )

        identidad, clave = self._clave_idempotencia(datos)
        existente = self.repository.obtener_por_clave(db, observacion_id, clave)
        if existente is not None:
            if not self._coincide(existente, datos, identidad):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="La identidad de origen ya existe con metadatos o hashes diferentes.",
                )
            return existente, False

        adquisicion = AdquisicionObservacionDigital(
            observacion_digital_id=observacion_id,
            origen=datos.origen.strip(),
            fuente=datos.fuente.strip(),
            identidad_operacion=identidad,
            clave_idempotencia=clave,
            inventario_externo_id=(
                datos.inventario_externo_id.strip()
                if datos.inventario_externo_id
                else None
            ),
            ejecucion_externa_id=(
                datos.ejecucion_externa_id.strip()
                if datos.ejecucion_externa_id
                else None
            ),
            periodo_documental_desde=datos.periodo_documental_desde,
            periodo_documental_hasta=datos.periodo_documental_hasta,
            fecha_adquisicion=datos.fecha_adquisicion,
            estado_origen=datos.estado_origen.strip() if datos.estado_origen else None,
            estado_incorporacion="NO_INCORPORADA",
            referencia_documental=datos.referencia_documental,
            hashes_documentales={
                nombre.strip(): digest.lower()
                for nombre, digest in (datos.hashes_documentales or {}).items()
            },
            version_marco=datos.version_marco,
            marco_snapshot=datos.marco_snapshot,
        )

        try:
            self.repository.crear(db, adquisicion)
            db.commit()
            db.refresh(adquisicion)
            return adquisicion, True
        except IntegrityError:
            # La restricción única resuelve la carrera entre solicitudes concurrentes.
            db.rollback()
            existente = self.repository.obtener_por_clave(db, observacion_id, clave)
            if existente is None:
                raise
            if not self._coincide(existente, datos, identidad):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="La identidad de origen ya existe con metadatos o hashes diferentes.",
                )
            return existente, False

    def listar(self, db: Session, observacion_id: UUID):
        if self.observaciones.obtener_por_id(db, observacion_id) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Observación digital no encontrada.",
            )
        return self.repository.listar_por_observacion(db, observacion_id)
