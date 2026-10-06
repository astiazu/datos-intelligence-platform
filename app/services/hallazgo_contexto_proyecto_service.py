# app\services\hallazgo_contexto_proyecto_service.py

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.hallazgo_contexto_proyecto import (
    HallazgoContextoProyecto,
)
from app.repositories.contexto_inicial_proyecto_repository import (
    ContextoInicialProyectoRepository,
)
from app.repositories.fuente_contexto_proyecto_repository import (
    FuenteContextoProyectoRepository,
)
from app.repositories.hallazgo_contexto_proyecto_repository import (
    HallazgoContextoProyectoRepository,
)
from app.schemas.hallazgo_contexto_proyecto import (
    HallazgoContextoProyectoCreate,
)


class HallazgoContextoProyectoService:

    def __init__(self):
        self.repository = (
            HallazgoContextoProyectoRepository()
        )
        self.fuente_repository = (
            FuenteContextoProyectoRepository()
        )
        self.contexto_repository = (
            ContextoInicialProyectoRepository()
        )

    def listar_por_contexto(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> list[HallazgoContextoProyecto]:

        contexto = self.contexto_repository.obtener_por_id(
            db,
            contexto_id,
        )

        if not contexto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Contexto inicial no encontrado",
            )

        return self.repository.listar_por_contexto(
            db,
            contexto_id,
        )

    def crear(
        self,
        db: Session,
        data: HallazgoContextoProyectoCreate,
    ) -> HallazgoContextoProyecto:

        contexto = self.contexto_repository.obtener_por_id(
            db,
            data.contexto_id,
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
                    "No se pueden agregar hallazgos a un "
                    "contexto inicial aprobado"
                ),
            )

        fuentes = []

        for fuente_id in dict.fromkeys(
            data.fuente_ids
        ):
            fuente = self.fuente_repository.obtener_por_id(
                db,
                fuente_id,
            )

            if not fuente:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=(
                        "Fuente de contexto no encontrada: "
                        f"{fuente_id}"
                    ),
                )

            if fuente.contexto_id != data.contexto_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "La fuente no pertenece al mismo "
                        "contexto inicial que el hallazgo"
                    ),
                )

            fuentes.append(fuente)

        hallazgo = HallazgoContextoProyecto(
            contexto_id=data.contexto_id,
            contenido=data.contenido.strip(),
            categoria=(
                data.categoria.strip()
                if data.categoria
                else None
            ),
            incertidumbre=(
                data.incertidumbre.strip()
                if data.incertidumbre
                else None
            ),
        )

        hallazgo.fuentes = fuentes

        return self.repository.crear(
            db,
            hallazgo,
        )