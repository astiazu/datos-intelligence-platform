import hashlib
import json
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.adquisicion_observacion_digital import AdquisicionObservacionDigital
from app.models.publicacion_digital_observada import PublicacionDigitalObservada
from app.models.snapshot_metrica_publicacion_digital import SnapshotMetricaPublicacionDigital
from app.repositories.snapshot_metrica_publicacion_digital_repository import SnapshotMetricaPublicacionDigitalRepository
from app.schemas.snapshot_metrica_publicacion_digital import SnapshotMetricaCreate


class SnapshotMetricaPublicacionDigitalService:
    def __init__(self):
        self.repository = SnapshotMetricaPublicacionDigitalRepository()

    @staticmethod
    def _contenido(datos: SnapshotMetricaCreate) -> dict:
        return datos.model_dump(mode="json", exclude={"identidad_lectura"})

    @classmethod
    def _huella(cls, datos: SnapshotMetricaCreate) -> str:
        canonico = json.dumps(cls._contenido(datos), sort_keys=True,
                              separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(canonico.encode("utf-8")).hexdigest()

    @staticmethod
    def _conflicto():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail="La identidad de lectura ya existe con contenido diferente.")

    @staticmethod
    def _resolver_indicador_original(db: Session, observacion_id: UUID,
                                     publicacion_id: UUID, referencia) -> tuple[dict, tuple[UUID, str]]:
        visitados: set[tuple[UUID, str]] = set()
        snapshot_id, nombre = referencia.snapshot_id, referencia.indicador
        while True:
            clave = (snapshot_id, nombre)
            if clave in visitados:
                raise HTTPException(status_code=422, detail="La referencia heredada contiene un ciclo.")
            visitados.add(clave)
            origen = db.get(SnapshotMetricaPublicacionDigital, snapshot_id)
            if (origen is None or origen.observacion_digital_id != observacion_id
                    or origen.publicacion_id != publicacion_id):
                raise HTTPException(status_code=422,
                                    detail="El origen heredado no existe o pertenece a otra publicación u observación.")
            indicador = (origen.indicadores or {}).get(nombre)
            if not isinstance(indicador, dict):
                raise HTTPException(status_code=422, detail="No existe el indicador de origen referenciado.")
            if indicador.get("estado") == "OBSERVADO":
                if indicador.get("valor") is None:
                    raise HTTPException(status_code=422, detail="La medición observada de origen no tiene valor.")
                return indicador, (snapshot_id, nombre)
            if indicador.get("estado") != "HEREDADO":
                raise HTTPException(status_code=422,
                                    detail="La referencia heredada no resuelve a una medición observada.")
            siguiente = indicador.get("heredado_de")
            if not isinstance(siguiente, dict) or not siguiente.get("snapshot_id") or not siguiente.get("indicador"):
                raise HTTPException(status_code=422, detail="El origen heredado tiene una referencia incompleta.")
            try:
                snapshot_id = UUID(str(siguiente["snapshot_id"]))
            except (TypeError, ValueError):
                raise HTTPException(status_code=422, detail="El origen heredado tiene un snapshot_id inválido.")
            nombre = str(siguiente["indicador"])

    @classmethod
    def _normalizar_heredadas(cls, db: Session, observacion_id: UUID,
                              publicacion_id: UUID, datos: SnapshotMetricaCreate) -> SnapshotMetricaCreate:
        contenido = datos.model_dump(mode="python")
        for nombre, indicador in datos.indicadores.items():
            if indicador.estado != "HEREDADO":
                continue
            original, terminal = cls._resolver_indicador_original(
                db, observacion_id, publicacion_id, indicador.heredado_de
            )
            recibida = indicador.heredado_de
            inmediata = (
                {"snapshot_id": str(recibida.snapshot_id), "indicador": recibida.indicador}
                if (recibida.snapshot_id, recibida.indicador) != terminal else None
            )
            contenido["indicadores"][nombre].update({
                "valor": original.get("valor"),
                "fuente": original.get("fuente"),
                "fecha_observada": original.get("fecha_observada"),
                "fecha_recuperada": original.get("fecha_recuperada"),
                "procedencia": original.get("procedencia"),
                "heredado_de": {"snapshot_id": str(terminal[0]), "indicador": terminal[1]},
                "heredado_de_inmediato": inmediata,
            })
        return SnapshotMetricaCreate.model_validate(contenido)

    def registrar(self, db: Session, observacion_id: UUID, publicacion_id: UUID,
                  adquisicion_id: UUID, datos: SnapshotMetricaCreate):
        publicacion = db.get(PublicacionDigitalObservada, publicacion_id)
        adquisicion = db.get(AdquisicionObservacionDigital, adquisicion_id)
        if (publicacion is None or publicacion.observacion_digital_id != observacion_id
                or adquisicion is None or adquisicion.observacion_digital_id != observacion_id):
            raise HTTPException(status_code=404,
                                detail="Publicación, adquisición u observación no encontrada.")

        datos = self._normalizar_heredadas(db, observacion_id, publicacion_id, datos)
        huella = self._huella(datos)
        existente = self.repository.obtener_por_identidad(
            db, adquisicion_id, publicacion_id, datos.identidad_lectura.strip())
        if existente is not None:
            if existente.huella_contenido != huella:
                self._conflicto()
            return existente, False

        snapshot = SnapshotMetricaPublicacionDigital(
            observacion_digital_id=observacion_id,
            publicacion_id=publicacion_id,
            adquisicion_id=adquisicion_id,
            identidad_lectura=datos.identidad_lectura.strip(),
            huella_contenido=huella,
            indicadores={k: v.model_dump(mode="json") for k, v in datos.indicadores.items()},
            fecha_observada=datos.fecha_observada,
            fecha_recuperada=datos.fecha_recuperada,
            fuente=datos.fuente,
            procedencia=datos.procedencia,
            referencias_documentales=datos.referencias_documentales,
        )
        try:
            self.repository.crear(db, snapshot)
            db.commit()
            db.refresh(snapshot)
            return snapshot, True
        except IntegrityError:
            db.rollback()
            existente = self.repository.obtener_por_identidad(
                db, adquisicion_id, publicacion_id, datos.identidad_lectura.strip())
            if existente is None:
                raise
            if existente.huella_contenido != huella:
                self._conflicto()
            return existente, False

    def listar_publicacion(self, db: Session, observacion_id: UUID, publicacion_id: UUID):
        publicacion = db.get(PublicacionDigitalObservada, publicacion_id)
        if publicacion is None or publicacion.observacion_digital_id != observacion_id:
            raise HTTPException(status_code=404, detail="Publicación no encontrada.")
        return self.repository.listar_publicacion(db, observacion_id, publicacion_id)

    def listar_adquisicion(self, db: Session, observacion_id: UUID, adquisicion_id: UUID):
        adquisicion = db.get(AdquisicionObservacionDigital, adquisicion_id)
        if adquisicion is None or adquisicion.observacion_digital_id != observacion_id:
            raise HTTPException(status_code=404, detail="Adquisición no encontrada.")
        return self.repository.listar_adquisicion(db, observacion_id, adquisicion_id)
