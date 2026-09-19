# app/api/routes/contexto_fuente_router.py

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.schemas.contexto_fuente import (
    ContextoFuenteCreate,
    ContextoFuenteRead,
    ContextoFuenteUpdate,
)
from app.services.contexto_fuente_service import ContextoFuenteService
from app.services.fuente_service import FuenteService


router = APIRouter(
    prefix="/contextos-fuente",
    tags=["Escucha - Contextos"],
)

service = ContextoFuenteService()
fuente_service = FuenteService()


@router.get(
    "/fuente/{fuente_id}",
    response_model=list[ContextoFuenteRead],
)
def listar_contextos_por_fuente(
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
    "/{contexto_id}",
    response_model=ContextoFuenteRead,
)
def obtener_contexto(
    contexto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contexto = service.obtener(
        db,
        contexto_id,
    )

    fuente = fuente_service.obtener(
        db,
        contexto.fuente_id,
    )

    verificar_acceso_cliente(
        db,
        usuario,
        fuente.cliente_id,
    )

    return contexto


@router.post(
    "",
    response_model=ContextoFuenteRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_contexto(
    data: ContextoFuenteCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    fuente = fuente_service.obtener(
        db,
        data.fuente_id,
    )

    verificar_acceso_cliente(
        db,
        usuario,
        fuente.cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.crear(
        db,
        data,
    )


@router.patch(
    "/{contexto_id}",
    response_model=ContextoFuenteRead,
)
def actualizar_contexto(
    contexto_id: UUID,
    data: ContextoFuenteUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    contexto = service.obtener(
        db,
        contexto_id,
    )

    fuente = fuente_service.obtener(
        db,
        contexto.fuente_id,
    )

    verificar_acceso_cliente(
        db,
        usuario,
        fuente.cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.actualizar(
        db,
        contexto_id,
        data,
    )