# app/services/actor_fuente_service.py

import unicodedata
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.actor_fuente import ActorFuente
from app.repositories.actor_fuente_repository import ActorFuenteRepository
from app.repositories.fuente_repository import FuenteRepository
from app.schemas.actor_fuente import (
    ActorFuenteCreate,
    ActorFuenteUpdate,
)


class ActorFuenteService:

    def __init__(self):
        self.repository = ActorFuenteRepository()
        self.fuente_repository = FuenteRepository()

    @staticmethod
    def normalizar_clave(nombre: str | None) -> str | None:
        if not nombre:
            return None

        nombre = unicodedata.normalize("NFKC", nombre)
        nombre = " ".join(nombre.strip().lower().split())

        return nombre or None

    def listar_por_fuente(
        self,
        db: Session,
        fuente_id: UUID,
    ) -> list[ActorFuente]:

        return self.repository.listar_por_fuente(
            db,
            fuente_id,
        )

    def obtener(
        self,
        db: Session,
        actor_id: UUID,
    ) -> ActorFuente:

        actor = self.repository.obtener_por_id(
            db,
            actor_id,
        )

        if not actor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Actor de fuente no encontrado",
            )

        return actor

    def obtener_o_crear(
        self,
        db: Session,
        data: ActorFuenteCreate,
    ) -> ActorFuente:

        fuente = self.fuente_repository.obtener_por_id(
            db,
            data.fuente_id,
        )

        if not fuente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Fuente no encontrada",
            )

        # Si existe un ID externo fiable, tiene prioridad.
        if data.id_externo:
            existente = self.repository.obtener_por_id_externo(
                db,
                data.fuente_id,
                data.id_externo,
            )

            if existente:
                return existente

        clave = self.normalizar_clave(
            data.nombre_visible
        )

        # Para capturas sin ID externo (por ejemplo PDF),
        # usamos la clave visible normalizada dentro de la Fuente.
        if clave:
            existente = self.repository.obtener_por_clave_normalizada(
                db,
                data.fuente_id,
                clave,
            )

            if existente:
                return existente

        actor = ActorFuente(
            fuente_id=data.fuente_id,
            id_externo=data.id_externo,
            nombre_visible=data.nombre_visible,
            clave_normalizada=clave,
            metadata_original=data.metadata_original,
            primera_aparicion=data.primera_aparicion,
            ultima_aparicion=data.ultima_aparicion,
        )

        return self.repository.crear(
            db,
            actor,
        )

    def actualizar(
        self,
        db: Session,
        actor_id: UUID,
        data: ActorFuenteUpdate,
    ) -> ActorFuente:

        actor = self.obtener(
            db,
            actor_id,
        )

        cambios = data.model_dump(
            exclude_unset=True
        )

        if "nombre_visible" in cambios:
            cambios["clave_normalizada"] = self.normalizar_clave(
                cambios["nombre_visible"]
            )

        for campo, valor in cambios.items():
            setattr(
                actor,
                campo,
                valor,
            )

        return self.repository.guardar(
            db,
            actor,
        )