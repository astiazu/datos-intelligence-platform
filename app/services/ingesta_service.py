# app/services/ingesta_service.py

from pathlib import Path
import shutil
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.ingesta import Ingesta
from app.repositories.contexto_fuente_repository import (
    ContextoFuenteRepository,
)
from app.repositories.ingesta_repository import IngestaRepository
from app.schemas.ingesta import (
    IngestaCreate,
    IngestaUpdate,
)


class IngestaService:

    def __init__(self):
        self.repository = IngestaRepository()
        self.contexto_repository = ContextoFuenteRepository()

    def listar_por_contexto(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> list[Ingesta]:

        return self.repository.listar_por_contexto(
            db,
            contexto_id,
        )

    def obtener(
        self,
        db: Session,
        ingesta_id: UUID,
    ) -> Ingesta:

        ingesta = self.repository.obtener_por_id(
            db,
            ingesta_id,
        )

        if not ingesta:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ingesta no encontrada",
            )

        return ingesta

    def crear(
        self,
        db: Session,
        data: IngestaCreate,
    ) -> Ingesta:

        contexto = self.contexto_repository.obtener_por_id(
            db,
            data.contexto_id,
        )

        if not contexto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Contexto de fuente no encontrado",
            )

        # Si existe hash, evitamos importar dos veces
        # exactamente el mismo archivo dentro del mismo contexto.
        if data.archivo_hash:
            existente = self.repository.obtener_por_hash(
                db,
                data.contexto_id,
                data.archivo_hash,
            )

            if existente:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Este archivo ya fue ingerido para el contexto",
                )

        ingesta = Ingesta(
            contexto_id=data.contexto_id,
            metodo=data.metodo,
            fecha_captura=data.fecha_captura,
            archivo_nombre=data.archivo_nombre,
            archivo_hash=data.archivo_hash,
            archivo_referencia=data.archivo_referencia,
            parser=data.parser,
            parser_version=data.parser_version,
            estado=data.estado,
            extraccion_archivo=data.extraccion_archivo,
            completitud_fuente=data.completitud_fuente,
            cantidad_registros=data.cantidad_registros,
            metadata_ingesta=data.metadata_ingesta,
        )

        return self.repository.crear(
            db,
            ingesta,
        )

    def actualizar(
        self,
        db: Session,
        ingesta_id: UUID,
        data: IngestaUpdate,
    ) -> Ingesta:

        ingesta = self.obtener(
            db,
            ingesta_id,
        )

        cambios = data.model_dump(
            exclude_unset=True
        )

        for campo, valor in cambios.items():
            setattr(
                ingesta,
                campo,
                valor,
            )

        return self.repository.guardar(
            db,
            ingesta,
        )

    def eliminar_vacia(
        self,
        db: Session,
        ingesta_id: UUID,
    ) -> None:

        ingesta = self.obtener(
            db,
            ingesta_id,
        )

        if ingesta.cantidad_registros != 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Solo se pueden eliminar directamente "
                    "ingestas sin registros"
                ),
            )

        archivo_referencia = ingesta.archivo_referencia

        self.repository.eliminar(
            db,
            ingesta,
        )

        if not archivo_referencia:
            return

        ruta_archivo = Path(archivo_referencia)
        directorio_ingesta = ruta_archivo.parent

        if directorio_ingesta.name != str(ingesta_id):
            return

        if directorio_ingesta.is_dir():
            try:
                shutil.rmtree(directorio_ingesta)
            except OSError:
                # La ingesta ya fue eliminada de la base.
                # Un fallo de limpieza física no debe convertir
                # la operación en un falso error HTTP.
                pass