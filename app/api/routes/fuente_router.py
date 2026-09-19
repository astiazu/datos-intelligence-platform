# app/api/routes/fuente_router.py

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.schemas.fuente import (
    FuenteCreate,
    FuenteRead,
    FuenteUpdate,
)
from app.services.fuente_service import FuenteService


router = APIRouter(
    prefix="/fuentes",
    tags=["Escucha - Fuentes"],
)

service = FuenteService()


@router.get(
    "/cliente/{cliente_id}",
    response_model=list[FuenteRead],
)
def listar_fuentes_por_cliente(
    cliente_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_cliente(
        db,
        usuario,
        cliente_id,
    )

    return service.listar_por_cliente(
        db,
        cliente_id,
    )


@router.get(
    "/{fuente_id}",
    response_model=FuenteRead,
)
def obtener_fuente(
    fuente_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    fuente = service.obtener(
        db,
        fuente_id,
    )

    verificar_acceso_cliente(
        db,
        usuario,
        fuente.cliente_id,
    )

    return fuente


@router.post(
    "",
    response_model=FuenteRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_fuente(
    data: FuenteCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_cliente(
        db,
        usuario,
        data.cliente_id,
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
    "/{fuente_id}",
    response_model=FuenteRead,
)
def actualizar_fuente(
    fuente_id: UUID,
    data: FuenteUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    fuente = service.obtener(
        db,
        fuente_id,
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
        fuente_id,
        data,
    )