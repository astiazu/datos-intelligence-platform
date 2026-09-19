# app/services/contenido_service.py

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.contenido import Contenido
from app.repositories.contenido_repository import ContenidoRepository
from app.repositories.ingesta_repository import IngestaRepository
from app.repositories.contexto_fuente_repository import ContextoFuenteRepository
from app.repositories.actor_fuente_repository import ActorFuenteRepository
from app.schemas.contenido import (
    ContenidoCreate,
    ContenidoUpdate,
)


class ContenidoService:

    def __init__(self):
        self.repository = ContenidoRepository()
        self.ingesta_repository = IngestaRepository()
        self.contexto_repository = ContextoFuenteRepository()
        self.actor_repository = ActorFuenteRepository()

    def listar_por_ingesta(
        self,
        db: Session,
        ingesta_id: UUID,
    ) -> list[Contenido]:

        return self.repository.listar_por_ingesta(
            db,
            ingesta_id,
        )

    def obtener(
        self,
        db: Session,
        contenido_id: UUID,
    ) -> Contenido:

        contenido = self.repository.obtener_por_id(
            db,
            contenido_id,
        )

        if not contenido:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Contenido no encontrado",
            )

        return contenido

    def crear(
        self,
        db: Session,
        data: ContenidoCreate,
    ) -> Contenido:

        # -------------------------------------------------
        # 1. La Ingesta debe existir
        # -------------------------------------------------
        ingesta = self.ingesta_repository.obtener_por_id(
            db,
            data.ingesta_id,
        )

        if not ingesta:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ingesta no encontrada",
            )

        # -------------------------------------------------
        # 2. El Contexto debe existir
        # -------------------------------------------------
        contexto = self.contexto_repository.obtener_por_id(
            db,
            data.contexto_id,
        )

        if not contexto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Contexto de fuente no encontrado",
            )

        # -------------------------------------------------
        # 3. La Ingesta debe pertenecer al Contexto
        # -------------------------------------------------
        if ingesta.contexto_id != data.contexto_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="La ingesta no pertenece al contexto indicado",
            )

        # -------------------------------------------------
        # 4. Si hay ActorFuente, debe existir
        #    y pertenecer a la misma Fuente del Contexto
        # -------------------------------------------------
        if data.actor_fuente_id:

            actor = self.actor_repository.obtener_por_id(
                db,
                data.actor_fuente_id,
            )

            if not actor:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Actor de fuente no encontrado",
                )

            if actor.fuente_id != contexto.fuente_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="El actor no pertenece a la fuente del contexto",
                )

        # -------------------------------------------------
        # 5. Si hay contenido padre, debe pertenecer
        #    a la misma Ingesta y Contexto
        # -------------------------------------------------
        if data.contenido_padre_id:

            padre = self.repository.obtener_por_id(
                db,
                data.contenido_padre_id,
            )

            if not padre:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Contenido padre no encontrado",
                )

            if (
                padre.ingesta_id != data.ingesta_id
                or padre.contexto_id != data.contexto_id
            ):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="El contenido padre no pertenece a la misma ingesta y contexto",
                )

        # -------------------------------------------------
        # 6. Evitar duplicado dentro de la misma Ingesta
        #    cuando existe un ID externo
        # -------------------------------------------------
        if data.id_externo:

            existente = self.repository.obtener_por_id_externo(
                db,
                data.ingesta_id,
                data.id_externo,
            )

            if existente:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="El contenido ya existe en esta ingesta",
                )

        contenido = Contenido(
            ingesta_id=data.ingesta_id,
            contexto_id=data.contexto_id,
            actor_fuente_id=data.actor_fuente_id,
            contenido_padre_id=data.contenido_padre_id,
            id_externo=data.id_externo,
            tipo=data.tipo,
            autor_visible_original=data.autor_visible_original,
            responde_a_visible=data.responde_a_visible,
            texto_original=data.texto_original,
            fecha_origen=data.fecha_origen,
            fecha_visible_original=data.fecha_visible_original,
            interacciones=data.interacciones,
            editado=data.editado,
            truncado=data.truncado,
            confianza_extraccion=data.confianza_extraccion,
            metadata_original=data.metadata_original,
        )

        return self.repository.crear(
            db,
            contenido,
        )

    def actualizar(
        self,
        db: Session,
        contenido_id: UUID,
        data: ContenidoUpdate,
    ) -> Contenido:

        contenido = self.obtener(
            db,
            contenido_id,
        )

        cambios = data.model_dump(
            exclude_unset=True
        )

        for campo, valor in cambios.items():
            setattr(
                contenido,
                campo,
                valor,
            )

        return self.repository.guardar(
            db,
            contenido,
        )