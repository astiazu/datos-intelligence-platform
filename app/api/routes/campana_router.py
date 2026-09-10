# app/api/routes/campana_router.py
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import (
    get_current_user,
    require_platform_admin,
)
from app.api.dependencies.tenant import (
    verificar_acceso_campana,
    verificar_acceso_investigacion,
)
from app.core.database import get_db
from app.models.enums import EstadoCampana, RolUsuarioCliente
from app.models.usuario import Usuario
from app.schemas.campana import (
    CampanaCreate,
    CampanaRead,
    CampanaResumen,
    CampanaUpdate,
)
from app.services.campana_service import CampanaService


router = APIRouter(
    prefix="/campanas",
    tags=["Campañas"],
)


@router.get(
    "",
    response_model=list[CampanaResumen],
)
def listar_campanas(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_platform_admin),
):
    return CampanaService.listar(db)


@router.get(
    "/investigacion/{investigacion_id}",
    response_model=list[CampanaResumen],
)
def listar_campanas_por_investigacion(
    investigacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_investigacion(
        db,
        usuario,
        investigacion_id,
    )

    return CampanaService.listar_por_investigacion(
        db,
        investigacion_id,
    )


@router.get(
    "/estado/{estado}",
    response_model=list[CampanaResumen],
)
def listar_campanas_por_estado(
    estado: EstadoCampana,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_platform_admin),
):
    return CampanaService.listar_por_estado(
        db,
        estado,
    )


@router.get(
    "/{campana_id}",
    response_model=CampanaRead,
)
def obtener_campana(
    campana_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_campana(
        db,
        usuario,
        campana_id,
    )

    return CampanaService.obtener(
        db,
        campana_id,
    )


@router.post(
    "",
    response_model=CampanaRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_campana(
    datos: CampanaCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_investigacion(
        db,
        usuario,
        datos.investigacion_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return CampanaService.crear(
        db,
        datos,
    )


@router.patch(
    "/{campana_id}",
    response_model=CampanaRead,
)
def actualizar_campana(
    campana_id: UUID,
    datos: CampanaUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_campana(
        db,
        usuario,
        campana_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return CampanaService.actualizar(
        db,
        campana_id,
        datos,
    )


@router.post(
    "/{campana_id}/preparar",
    response_model=CampanaRead,
)
def preparar_campana(
    campana_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_campana(
        db,
        usuario,
        campana_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return CampanaService.preparar(
        db,
        campana_id,
    )


@router.post(
    "/{campana_id}/iniciar",
    response_model=CampanaRead,
)
def iniciar_campana(
    campana_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_campana(
        db,
        usuario,
        campana_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return CampanaService.iniciar(
        db,
        campana_id,
    )


@router.post(
    "/{campana_id}/pausar",
    response_model=CampanaRead,
)
def pausar_campana(
    campana_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_campana(
        db,
        usuario,
        campana_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return CampanaService.pausar(
        db,
        campana_id,
    )


@router.post(
    "/{campana_id}/reanudar",
    response_model=CampanaRead,
)
def reanudar_campana(
    campana_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_campana(
        db,
        usuario,
        campana_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return CampanaService.reanudar(
        db,
        campana_id,
    )


@router.post(
    "/{campana_id}/cerrar",
    response_model=CampanaRead,
)
def cerrar_campana(
    campana_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_campana(
        db,
        usuario,
        campana_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return CampanaService.cerrar(
        db,
        campana_id,
    )


@router.post(
    "/{campana_id}/archivar",
    response_model=CampanaRead,
)
def archivar_campana(
    campana_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_campana(
        db,
        usuario,
        campana_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return CampanaService.archivar(
        db,
        campana_id,
    )