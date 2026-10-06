# .\app\api\routes\escucha_contexto_router.py

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.tenant import verificar_acceso_escucha
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario

from app.schemas.escucha_contexto import (
    EscuchaContextoCreate,
    EscuchaContextoRead,
    EscuchaContextoUpdate,
)

from app.services.escucha_contexto_service import (
    EscuchaContextoService,
)


router = APIRouter(
    prefix="/escuchas-contextos",
    tags=["Escuchas - Contextos"],
)

service = EscuchaContextoService()


@router.get(
    "/escucha/{escucha_id}",
    response_model=list[EscuchaContextoRead],
)
def listar_contextos_por_escucha(
    escucha_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_escucha(
        db,
        usuario,
        escucha_id,
    )

    return service.listar_por_escucha(
        db,
        escucha_id,
    )


@router.get(
    "/escucha/{escucha_id}/contexto/{contexto_id}",
    response_model=EscuchaContextoRead,
)
def obtener_vinculo(
    escucha_id: UUID,
    contexto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_escucha(
        db,
        usuario,
        escucha_id,
    )

    return service.obtener(
        db,
        escucha_id,
        contexto_id,
    )


@router.post(
    "",
    response_model=EscuchaContextoRead,
    status_code=status.HTTP_201_CREATED,
)
def vincular_contexto(
    data: EscuchaContextoCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_escucha(
        db,
        usuario,
        data.escucha_id,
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
    "/escucha/{escucha_id}/contexto/{contexto_id}",
    response_model=EscuchaContextoRead,
)
def actualizar_vinculo(
    escucha_id: UUID,
    contexto_id: UUID,
    data: EscuchaContextoUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_escucha(
        db,
        usuario,
        escucha_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.actualizar(
        db,
        escucha_id,
        contexto_id,
        data,
    )


@router.delete(
    "/escucha/{escucha_id}/contexto/{contexto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def desvincular_contexto(
    escucha_id: UUID,
    contexto_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_escucha(
        db,
        usuario,
        escucha_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    service.desvincular(
        db,
        escucha_id,
        contexto_id,
    )