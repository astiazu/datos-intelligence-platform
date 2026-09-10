# app\api\routes\clientes.py
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import (
    get_current_user,
    require_platform_admin,
)
from app.api.dependencies.tenant import verificar_acceso_cliente
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.schemas.cliente import (
    ClienteCreate,
    ClienteRead,
    ClienteUpdate,
)
from app.services.cliente_service import ClienteService


router = APIRouter(
    prefix="/clientes",
    tags=["Clientes"],
)

service = ClienteService()


@router.get(
    "",
    response_model=list[ClienteRead],
)
def listar_clientes(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_platform_admin),
):
    return service.listar(db)


@router.get(
    "/{cliente_id}",
    response_model=ClienteRead,
)
def obtener_cliente(
    cliente_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_cliente(
        db,
        usuario,
        cliente_id,
    )

    return service.obtener(
        db,
        cliente_id,
    )


@router.post(
    "",
    response_model=ClienteRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_cliente(
    data: ClienteCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_platform_admin),
):
    return service.crear(
        db,
        data,
    )


@router.patch(
    "/{cliente_id}",
    response_model=ClienteRead,
)
def actualizar_cliente(
    cliente_id: UUID,
    data: ClienteUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_cliente(
        db,
        usuario,
        cliente_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
        ),
    )

    return service.actualizar(
        db,
        cliente_id,
        data,
    )