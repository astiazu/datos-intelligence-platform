# app/api/routes/usuario_cliente_router.py

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente, TipoUsuario
from app.models.usuario import Usuario
from app.models.usuario_cliente import UsuarioCliente
from app.repositories.usuario_cliente_repository import UsuarioClienteRepository
from app.schemas.usuario_cliente import (
    UsuarioClienteCreate,
    UsuarioClienteRead,
    UsuarioClienteUpdate,
)
from app.services.usuario_cliente_service import UsuarioClienteService


router = APIRouter(
    prefix="/membresias",
    tags=["Membresías"],
)


def get_service() -> UsuarioClienteService:
    return UsuarioClienteService()


def get_repository() -> UsuarioClienteRepository:
    return UsuarioClienteRepository()


# ---------------------------------------------------------
# MIS MEMBRESÍAS
# ---------------------------------------------------------

@router.get(
    "/me",
    response_model=list[UsuarioClienteRead],
)
def listar_mis_membresias(
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
    repository: UsuarioClienteRepository = Depends(get_repository),
):
    return repository.listar_por_usuario(
        db,
        usuario.id,
    )


# ---------------------------------------------------------
# MEMBRESÍAS DE UN CLIENTE
# ---------------------------------------------------------

@router.get(
    "/cliente/{cliente_id}",
    response_model=list[UsuarioClienteRead],
)
def listar_membresias_cliente(
    cliente_id: UUID,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
    repository: UsuarioClienteRepository = Depends(get_repository),
):
    verificar_acceso_cliente(
        db,
        usuario,
        cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
        ),
    )

    return repository.listar_por_cliente(
        db,
        cliente_id,
    )


# ---------------------------------------------------------
# CREAR MEMBRESÍA
# ---------------------------------------------------------

@router.post(
    "/cliente/{cliente_id}",
    response_model=UsuarioClienteRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_membresia(
    cliente_id: UUID,
    data: UsuarioClienteCreate,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
    service: UsuarioClienteService = Depends(get_service),
):
    verificar_acceso_cliente(
        db,
        usuario,
        cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
        ),
    )

    if data.cliente_id != cliente_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El cliente indicado no coincide con el cliente de la ruta.",
        )

    # Un administrador de cliente no puede crear
    # administradores globales; TipoUsuario pertenece al usuario,
    # no a la membresía.
    #
    # En v1 permitimos que ADMIN_CLIENTE administre
    # los roles tenant.
    return service.crear(
        db,
        data,
    )


# ---------------------------------------------------------
# ACTUALIZAR MEMBRESÍA
# ---------------------------------------------------------

@router.patch(
    "/{membresia_id}",
    response_model=UsuarioClienteRead,
)
def actualizar_membresia(
    membresia_id: UUID,
    data: UsuarioClienteUpdate,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
    service: UsuarioClienteService = Depends(get_service),
    repository: UsuarioClienteRepository = Depends(get_repository),
):
    membresia = repository.obtener_por_id(
        db,
        membresia_id,
    )

    if not membresia:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Membresía no encontrada.",
        )

    verificar_acceso_cliente(
        db,
        usuario,
        membresia.cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
        ),
    )

    return service.actualizar(
        db,
        membresia_id,
        data,
    )