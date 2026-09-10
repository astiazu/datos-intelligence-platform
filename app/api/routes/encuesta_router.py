# app/api/routes/encuesta_router.py
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import (
    get_current_user,
    require_platform_admin,
)
from app.api.dependencies.tenant import (
    verificar_acceso_encuesta,
    verificar_acceso_investigacion,
)
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.schemas.encuesta import (
    EncuestaCreate,
    EncuestaRead,
    EncuestaResumen,
    EncuestaSeccionCreate,
    EncuestaSeccionRead,
    EncuestaSeccionUpdate,
    EncuestaUpdate,
)
from app.services.encuesta_service import EncuestaService


router = APIRouter(
    prefix="/encuestas",
    tags=["Encuestas"],
)


def get_service() -> EncuestaService:
    return EncuestaService()


@router.get(
    "",
    response_model=list[EncuestaResumen],
)
def listar_encuestas(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_platform_admin),
    service: EncuestaService = Depends(get_service),
):
    return service.listar(db)


@router.get(
    "/investigacion/{investigacion_id}",
    response_model=list[EncuestaResumen],
)
def listar_encuestas_por_investigacion(
    investigacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
    service: EncuestaService = Depends(get_service),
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
    "/{encuesta_id}",
    response_model=EncuestaRead,
)
def obtener_encuesta(
    encuesta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
    service: EncuestaService = Depends(get_service),
):
    verificar_acceso_encuesta(
        db,
        usuario,
        encuesta_id,
    )

    return service.obtener_por_id(
        db,
        encuesta_id,
    )


@router.post(
    "",
    response_model=EncuestaRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_encuesta(
    data: EncuestaCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
    service: EncuestaService = Depends(get_service),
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
    "/{encuesta_id}",
    response_model=EncuestaRead,
)
def actualizar_encuesta(
    encuesta_id: UUID,
    data: EncuestaUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
    service: EncuestaService = Depends(get_service),
):
    verificar_acceso_encuesta(
        db,
        usuario,
        encuesta_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.actualizar(
        db,
        encuesta_id,
        data,
    )


@router.get(
    "/{encuesta_id}/secciones",
    response_model=list[EncuestaSeccionRead],
)
def listar_secciones(
    encuesta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
    service: EncuestaService = Depends(get_service),
):
    verificar_acceso_encuesta(
        db,
        usuario,
        encuesta_id,
    )

    return service.listar_secciones(
        db,
        encuesta_id,
    )


@router.post(
    "/{encuesta_id}/secciones",
    response_model=EncuestaSeccionRead,
    status_code=status.HTTP_201_CREATED,
)
def agregar_seccion(
    encuesta_id: UUID,
    data: EncuestaSeccionCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
    service: EncuestaService = Depends(get_service),
):
    verificar_acceso_encuesta(
        db,
        usuario,
        encuesta_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.agregar_seccion(
        db,
        encuesta_id,
        data,
    )


@router.patch(
    "/{encuesta_id}/secciones/{seccion_id}",
    response_model=EncuestaSeccionRead,
)
def actualizar_seccion(
    encuesta_id: UUID,
    seccion_id: UUID,
    data: EncuestaSeccionUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
    service: EncuestaService = Depends(get_service),
):
    verificar_acceso_encuesta(
        db,
        usuario,
        encuesta_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.actualizar_seccion(
        db,
        encuesta_id,
        seccion_id,
        data,
    )


@router.post(
    "/{encuesta_id}/congelar",
    response_model=EncuestaRead,
)
def congelar_encuesta(
    encuesta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
    service: EncuestaService = Depends(get_service),
):
    verificar_acceso_encuesta(
        db,
        usuario,
        encuesta_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.congelar(
        db,
        encuesta_id,
    )


@router.post(
    "/{encuesta_id}/archivar",
    response_model=EncuestaRead,
)
def archivar_encuesta(
    encuesta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
    service: EncuestaService = Depends(get_service),
):
    verificar_acceso_encuesta(
        db,
        usuario,
        encuesta_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return service.archivar(
        db,
        encuesta_id,
    )