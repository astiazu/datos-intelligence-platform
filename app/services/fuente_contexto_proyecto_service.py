# app\services\fuente_contexto_proyecto_service.py

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.fuente_contexto_proyecto import (
    FuenteContextoProyecto,
)
from app.repositories.contexto_inicial_proyecto_repository import (
    ContextoInicialProyectoRepository,
)
from app.repositories.fuente_contexto_proyecto_repository import (
    FuenteContextoProyectoRepository,
)
from app.schemas.fuente_contexto_proyecto import (
    FuenteContextoProyectoCreate,
)


class FuenteContextoProyectoService:

    def __init__(self):
        self.repository = FuenteContextoProyectoRepository()
        self.contexto_repository = (
            ContextoInicialProyectoRepository()
        )

    def listar_por_contexto(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> list[FuenteContextoProyecto]:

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
        data: FuenteContextoProyectoCreate,
    ) -> FuenteContextoProyecto:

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
                    "No se pueden agregar fuentes a un "
                    "contexto inicial aprobado"
                ),
            )

        fuente = FuenteContextoProyecto(
            contexto_id=data.contexto_id,
            url=data.url.strip(),
            titulo=(
                data.titulo.strip()
                if data.titulo
                else None
            ),
            tipo=(
                data.tipo.strip()
                if data.tipo
                else None
            ),
            publicado_en=data.publicado_en,
            metadatos=data.metadatos,
        )

        return self.repository.crear(
            db,
            fuente,
        )