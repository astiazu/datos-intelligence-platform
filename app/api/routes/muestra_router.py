# app/api/routes/muestra_router.py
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
    verificar_acceso_muestra,
)
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.schemas.muestra import (
    MuestraCreate,
    MuestraMiembroRead,
    MuestraRead,
    MuestraResumen,
    MuestraUpdate,
)
from app.services.muestra_service import MuestraService


router = APIRouter(
    prefix="/muestras",
    tags=["Muestras"],
)

service = MuestraService()


@router.get(
    "",
    response_model=list[MuestraResumen],
)
def listar_muestras(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_platform_admin),
):
    return service.listar(db)


@router.get(
    "/investigacion/{investigacion_id}",
    response_model=list[MuestraResumen],
)
def listar_muestras_por_investigacion(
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
    "/universo/{universo_id}",
    response_model=list[MuestraResumen],
)
def listar_muestras_por_universo(
    universo_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_universo(
        db,
        usuario,
        universo_id,
    )

    return service.listar_por_universo(
        db,
        universo_id,
    )


@router.get(
    "/{muestra_id}",
    response_model=MuestraRead,
)
def obtener_muestra(
    muestra_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    return verificar_acceso_muestra(
        db,
        usuario,
        muestra_id,
    )


@router.post(
    "",
    response_model=MuestraRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_muestra(
    data: MuestraCreate,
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

    verificar_acceso_universo(
        db,
        usuario,
        data.universo_id,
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
    "/{muestra_id}",
    response_model=MuestraRead,
)
def actualizar_muestra(
    muestra_id: UUID,
    data: MuestraUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_muestra(
        db,
        usuario,
        muestra_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.actualizar(
        db,
        muestra_id,
        data,
    )


@router.get(
    "/{muestra_id}/miembros",
    response_model=list[MuestraMiembroRead],
)
def listar_miembros_muestra(
    muestra_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_muestra(
        db,
        usuario,
        muestra_id,
    )

    return service.listar_miembros(
        db,
        muestra_id,
    )


@router.post(
    "/{muestra_id}/miembros/{contacto_id}",
    response_model=MuestraMiembroRead,
    status_code=status.HTTP_201_CREATED,
)
def agregar_miembro_muestra(
    muestra_id: UUID,
    contacto_id: UUID,
    estrato: str | None = None,
    cuota: str | None = None,
    orden_seleccion: int | None = None,
    probabilidad_seleccion: float | None = None,
    peso_diseno: float | None = None,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_muestra(
        db,
        usuario,
        muestra_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.agregar_miembro(
        db,
        muestra_id=muestra_id,
        contacto_id=contacto_id,
        estrato=estrato,
        cuota=cuota,
        orden_seleccion=orden_seleccion,
        probabilidad_seleccion=probabilidad_seleccion,
        peso_diseno=peso_diseno,
    )


@router.post(
    "/{muestra_id}/congelar",
    response_model=MuestraRead,
)
def congelar_muestra(
    muestra_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_muestra(
        db,
        usuario,
        muestra_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.congelar(
        db,
        muestra_id,
    )