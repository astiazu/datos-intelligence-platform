# app/api/routes/actor_fuente_router.py

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.usuario import Usuario
from app.schemas.actor_fuente import ActorFuenteRead
from app.services.actor_fuente_service import ActorFuenteService
from app.services.fuente_service import FuenteService


router = APIRouter(
    prefix="/actores-fuente",
    tags=["Escucha - Actores"],
)

service = ActorFuenteService()
fuente_service = FuenteService()


@router.get(
    "/fuente/{fuente_id}",
    response_model=list[ActorFuenteRead],
)
def listar_actores_por_fuente(
    fuente_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    fuente = fuente_service.obtener(
        db,
        fuente_id,
    )

    verificar_acceso_cliente(
        db,
        usuario,
        fuente.cliente_id,
    )

    return service.listar_por_fuente(
        db,
        fuente_id,
    )


@router.get(
    "/{actor_id}",
    response_model=ActorFuenteRead,
)
def obtener_actor(
    actor_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    actor = service.obtener(
        db,
        actor_id,
    )

    fuente = fuente_service.obtener(
        db,
        actor.fuente_id,
    )

    verificar_acceso_cliente(
        db,
        usuario,
        fuente.cliente_id,
    )

    return actor