# app/routers/universo_router.py
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import (
    get_current_user,
    require_platform_admin,
)
from app.api.dependencies.tenant import (
    verificar_acceso_investigacion,
    verificar_acceso_universo,
    verificar_contacto_utilizable_en_universo,
)
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.schemas.universo import (
    UniversoCreate,
    UniversoMiembroRead,
    UniversoRead,
    UniversoResumen,
    UniversoUpdate,
)
from app.services.universo_service import UniversoService


router = APIRouter(
    prefix="/universos",
    tags=["Universos"],
)

service = UniversoService()


@router.get(
    "",
    response_model=list[UniversoResumen],
)
def listar_universos(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_platform_admin),
):
    return service.listar(db)


@router.get(
    "/investigacion/{investigacion_id}",
    response_model=list[UniversoResumen],
)
def listar_universos_por_investigacion(
    investigacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
    )

    return service.listar_por_investigacion(
        db,
        investigacion_id,
    )


@router.get(
    "/{universo_id}",
    response_model=UniversoRead,
)
def obtener_universo(
    universo_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    return verificar_acceso_universo(
        db,
        usuario,
        universo_id,
    )


@router.post(
    "",
    response_model=UniversoRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_universo(
    data: UniversoCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_investigacion(
        db,
        usuario,
        data.investigacion_id,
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
    "/{universo_id}",
    response_model=UniversoRead,
)
def actualizar_universo(
    universo_id: UUID,
    data: UniversoUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_universo(
        db,
        usuario,
        universo_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.actualizar(
        db,
        universo_id,
        data,
    )


@router.get(
    "/{universo_id}/miembros",
    response_model=list[UniversoMiembroRead],
)
def listar_miembros_universo(
    universo_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_universo(
        db,
        usuario,
        universo_id,
    )

    return service.listar_miembros(
        db,
        universo_id,
    )


@router.post(
    "/{universo_id}/miembros/{contacto_id}",
    response_model=UniversoMiembroRead,
    status_code=status.HTTP_201_CREATED,
)
def agregar_miembro_universo(
    universo_id: UUID,
    contacto_id: UUID,
    elegible: bool,
    motivo_exclusion: str | None = None,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_contacto_utilizable_en_universo(
        db,
        usuario,
        universo_id,
        contacto_id,
    )

    return service.agregar_miembro(
        db,
        universo_id=universo_id,
        contacto_id=contacto_id,
        elegible=elegible,
        motivo_exclusion=motivo_exclusion,
    )


@router.post(
    "/{universo_id}/congelar",
    response_model=UniversoRead,
)
def congelar_universo(
    universo_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_universo(
        db,
        usuario,
        universo_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.congelar(
        db,
        universo_id,
    )


@router.post(
    "/{universo_id}/archivar",
    response_model=UniversoRead,
)
def archivar_universo(
    universo_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_universo(
        db,
        usuario,
        universo_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.archivar(
        db,
        universo_id,
    )