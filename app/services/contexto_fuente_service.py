# app/services/contexto_fuente_service.py

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.contexto_fuente import ContextoFuente
from app.repositories.contexto_fuente_repository import (
    ContextoFuenteRepository,
)
from app.repositories.fuente_repository import FuenteRepository
from app.schemas.contexto_fuente import (
    ContextoFuenteCreate,
    ContextoFuenteUpdate,
)


class ContextoFuenteService:

    def __init__(self):
        self.repository = ContextoFuenteRepository()
        self.fuente_repository = FuenteRepository()

    def listar_por_fuente(
        self,
        db: Session,
        fuente_id: UUID,
    ) -> list[ContextoFuente]:

        return self.repository.listar_por_fuente(
            db,
            fuente_id,
        )

    def obtener(
        self,
        db: Session,
        contexto_id: UUID,
    ) -> ContextoFuente:

        contexto = self.repository.obtener_por_id(
            db,
            contexto_id,
        )

        if not contexto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Contexto de fuente no encontrado",
            )

        return contexto

    def crear(
        self,
        db: Session,
        data: ContextoFuenteCreate,
    ) -> ContextoFuente:

        fuente = self.fuente_repository.obtener_por_id(
            db,
            data.fuente_id,
        )

        if not fuente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fuente no encontrada",
            )

        # Primero intentamos reconocer el contexto
        # mediante el identificador externo.
        if data.id_externo:
            existente = self.repository.obtener_por_id_externo(
                db,
                data.fuente_id,
                data.id_externo,
            )

            if existente:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="El contexto ya existe para esta fuente",
                )

        # Si tenemos URL, también evitamos crear nuevamente
        # la misma publicación/conversación.
        if data.url_origen:
            existente = self.repository.obtener_por_url(
                db,
                data.fuente_id,
                data.url_origen,
            )

            if existente:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="El contexto ya existe para esta fuente",
                )

        contexto = ContextoFuente(
            fuente_id=data.fuente_id,
            tipo=data.tipo,
            titulo=data.titulo,
            descripcion=data.descripcion,
            contenido_original=data.contenido_original,
            url_origen=data.url_origen,
            id_externo=data.id_externo,
            fecha_origen=data.fecha_origen,
            metadata_original=data.metadata_original,
        )

        return self.repository.crear(
            db,
            contexto,
        )

    def actualizar(
        self,
        db: Session,
        contexto_id: UUID,
        data: ContextoFuenteUpdate,
    ) -> ContextoFuente:

        contexto = self.obtener(
            db,
            contexto_id,
        )

        cambios = data.model_dump(
            exclude_unset=True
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