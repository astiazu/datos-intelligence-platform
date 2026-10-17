# app\services\observacion_digital_proyecto_service.py

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.observacion_digital_proyecto import (
    ObservacionDigitalProyecto,
)
from app.repositories.observacion_digital_proyecto_repository import (
    ObservacionDigitalProyectoRepository,
)
from app.repositories.proyecto_repository import ProyectoRepository
from app.schemas.observacion_digital_proyecto import (
    ObservacionDigitalProyectoCreate,
    ObservacionDigitalProyectoUpdate,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ObservacionDigitalProyectoService:

    def __init__(self):
        self.repository = ObservacionDigitalProyectoRepository()
        self.proyecto_repository = ProyectoRepository()

    def obtener_por_id(
        self,
        db: Session,
        observacion_id: UUID,
    ) -> ObservacionDigitalProyecto:

        observacion = self.repository.obtener_por_id(
            db,
            observacion_id,
        )

        if not observacion:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Observación digital no encontrada",
            )

        return observacion

    def listar_por_proyecto(
        self,
        db: Session,
        proyecto_id: UUID,
    ) -> list[ObservacionDigitalProyecto]:

        proyecto = self.proyecto_repository.obtener_por_id(
            db,
            proyecto_id,
        )

        if not proyecto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Proyecto no encontrado",
            )

        return self.repository.listar_por_proyecto(
            db,
            proyecto_id,
        )

    def crear(
        self,
        db: Session,
        data: ObservacionDigitalProyectoCreate,
    ) -> ObservacionDigitalProyecto:

        proyecto = self.proyecto_repository.obtener_por_id(
            db,
            data.proyecto_id,
        )

        if not proyecto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Proyecto no encontrado",
            )

        marco = data.marco_observacion.strip()

        if not marco:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El Marco de Observación es obligatorio",
            )

        observacion = ObservacionDigitalProyecto(
            proyecto_id=data.proyecto_id,
            nombre=data.nombre.strip(),
            descripcion=(
                data.descripcion.strip()
                if data.descripcion
                else None
            ),
            marco_observacion=marco,
            estado="BORRADOR",
        )

        return self.repository.crear(
            db,
            observacion,
        )

    def actualizar(
        self,
        db: Session,
        observacion_id: UUID,
        data: ObservacionDigitalProyectoUpdate,
    ) -> ObservacionDigitalProyecto:

        observacion = self.obtener_por_id(
            db,
            observacion_id,
        )

        cambios = data.model_dump(
            exclude_unset=True,
        )

        if (
            "nombre" in cambios
            and cambios["nombre"] is not None
        ):
            cambios["nombre"] = cambios["nombre"].strip()

        if (
            "descripcion" in cambios
            and cambios["descripcion"] is not None
        ):
            cambios["descripcion"] = cambios["descripcion"].strip()

        if "marco_observacion" in cambios:
            marco = cambios["marco_observacion"]

            if marco is None or not marco.strip():
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="El Marco de Observación es obligatorio",
                )

            cambios["marco_observacion"] = marco.strip()

        for campo, valor in cambios.items():
            setattr(
                observacion,
                campo,
                valor,
            )

        observacion.actualizado_en = utc_now()

        return self.repository.guardar(
            db,
            observacion,
        )