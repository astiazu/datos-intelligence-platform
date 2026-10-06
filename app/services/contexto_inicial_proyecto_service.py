# app\services\contexto_inicial_proyecto_service.py

from datetime import datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.contexto_inicial_proyecto import (
    ContextoInicialProyecto,
)
from app.repositories.contexto_inicial_proyecto_repository import (
    ContextoInicialProyectoRepository,
)
from app.repositories.proyecto_repository import (
    ProyectoRepository,
)
from app.schemas.contexto_inicial_proyecto import (
    ContextoInicialProyectoCreate,
    ContextoInicialProyectoUpdate,
)


class ContextoInicialProyectoService:

    def __init__(self):
        self.repository = (
            ContextoInicialProyectoRepository()
        )
        self.proyecto_repository = ProyectoRepository()

    def obtener_actual(
        self,
        db: Session,
        proyecto_id: UUID,
    ) -> ContextoInicialProyecto:

        proyecto = self.proyecto_repository.obtener_por_id(
            db,
            proyecto_id,
        )

        if not proyecto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Proyecto no encontrado",
            )

        contexto = (
            self.repository.obtener_actual_por_proyecto(
                db,
                proyecto_id,
            )
        )

        if not contexto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=(
                    "El proyecto todavía no tiene "
                    "contexto inicial"
                ),
            )

        return contexto

    def crear(
        self,
        db: Session,
        data: ContextoInicialProyectoCreate,
    ) -> ContextoInicialProyecto:

        proyecto = self.proyecto_repository.obtener_por_id(
            db,
            data.proyecto_id,
        )

        if not proyecto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Proyecto no encontrado",
            )

        existente = (
            self.repository.obtener_actual_por_proyecto(
                db,
                data.proyecto_id,
            )
        )

        if existente:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "El proyecto ya tiene un contexto "
                    "inicial"
                ),
            )

        contexto = ContextoInicialProyecto(
            proyecto_id=data.proyecto_id,
            estado="BORRADOR",
            objeto_analisis=data.objeto_analisis.strip(),
            ambito=(
                data.ambito.strip()
                if data.ambito
                else None
            ),
            proposito=data.proposito,
            sintesis=data.sintesis,
        )

        return self.repository.crear(
            db,
            contexto,
        )

    def actualizar(
        self,
        db: Session,
        contexto_id: UUID,
        data: ContextoInicialProyectoUpdate,
    ) -> ContextoInicialProyecto:

        contexto = self.repository.obtener_por_id(
            db,
            contexto_id,
        )

        if not contexto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Contexto inicial no encontrado",
            )

        if contexto.estado == "APROBADO":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Un contexto inicial aprobado "
                    "no puede modificarse"
                ),
            )

        cambios = data.model_dump(
            exclude_unset=True
        )

        if (
            "objeto_analisis" in cambios
            and cambios["objeto_analisis"] is not None
        ):
            cambios["objeto_analisis"] = (
                cambios["objeto_analisis"].strip()
            )

        if (
            "ambito" in cambios
            and cambios["ambito"] is not None
        ):
            cambios["ambito"] = (
                cambios["ambito"].strip()
            )

        for campo, valor in cambios.items():
            setattr(
                contexto,
                campo,
                valor,
            )

        return self.repository.guardar(
            db,
            contexto,
        )

    def aprobar(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> ContextoInicialProyecto:

        contexto = self.repository.obtener_por_id(
            db,
            contexto_id,
        )

        if not contexto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Contexto inicial no encontrado",
            )

            if contexto.estado == "APROBADO":
                return contexto

            if not contexto.sintesis or not contexto.sintesis.strip():
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "El contexto inicial no puede aprobarse "
                        "sin una síntesis generada"
                    ),
                )

            if not contexto.fuentes:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "El contexto inicial no puede aprobarse "
                        "sin fuentes de contexto"
                    ),
                )

            if not contexto.hallazgos:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "El contexto inicial no puede aprobarse "
                        "sin hallazgos de contexto"
                    ),
                )

            if not contexto.planes_investigacion:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "El contexto inicial no puede aprobarse "
                        "sin un plan de investigación"
                    ),
                )

            contexto.estado = "APROBADO"
            contexto.aprobado_en = datetime.now()

        return self.repository.guardar(
            db,
            contexto,
        )