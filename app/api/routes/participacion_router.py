# app/api/routes/participacion_router.py
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import (
    get_current_user,
    require_platform_admin,
)
from app.api.dependencies.tenant import (
    verificar_acceso_campana,
    verificar_acceso_participacion,
)
from app.core.database import get_db
from app.models.enums import (
    EstadoParticipacion,
    RolUsuarioCliente,
)
from app.models.usuario import Usuario
from app.schemas.participacion import (
    ParticipacionCreate,
    ParticipacionUpdate,
    ParticipacionRead,
    ParticipacionResumen,
    ParticipacionEstadoRequest,
    RegistrarContactoRequest,
)
from app.services.participacion_service import ParticipacionService


router = APIRouter(
    prefix="/participaciones",
    tags=["Participaciones"],
)


# ---------------------------------------------------------
# Consultas
# ---------------------------------------------------------

@router.get(
    "",
    response_model=list[ParticipacionResumen],
)
def listar_participaciones(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_platform_admin),
):
    return ParticipacionService.listar(db)


@router.get(
    "/campana/{campana_id}",
    response_model=list[ParticipacionResumen],
)
def listar_por_campana(
    campana_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_campana(
        db,
        usuario,
        campana_id,
    )

    return ParticipacionService.listar_por_campana(
        db,
        campana_id,
    )


@router.get(
    "/estado/{estado}",
    response_model=list[ParticipacionResumen],
)
def listar_por_estado(
    estado: EstadoParticipacion,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_platform_admin),
):
    return ParticipacionService.listar_por_estado(
        db,
        estado,
    )


@router.get(
    "/campana/{campana_id}/estado/{estado}",
    response_model=list[ParticipacionResumen],
)
def listar_por_campana_y_estado(
    campana_id: UUID,
    estado: EstadoParticipacion,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_campana(
        db,
        usuario,
        campana_id,
    )

    return ParticipacionService.listar_por_campana_y_estado(
        db,
        campana_id,
        estado,
    )


@router.get(
    "/{participacion_id}",
    response_model=ParticipacionRead,
)
def obtener_participacion(
    participacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_participacion(
        db,
        usuario,
        participacion_id,
    )

    return ParticipacionService.obtener(
        db,
        participacion_id,
    )


# ---------------------------------------------------------
# Crear / actualizar
# ---------------------------------------------------------

@router.post(
    "",
    response_model=ParticipacionRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_participacion(
    data: ParticipacionCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_campana(
        db,
        usuario,
        data.campana_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return ParticipacionService.crear(
        db,
        data,
    )


@router.patch(
    "/{participacion_id}",
    response_model=ParticipacionRead,
)
def actualizar_participacion(
    participacion_id: UUID,
    data: ParticipacionUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_participacion(
        db,
        usuario,
        participacion_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return ParticipacionService.actualizar(
        db,
        participacion_id,
        data,
    )


# ---------------------------------------------------------
# Máquina de estados
# ---------------------------------------------------------

@router.post(
    "/{participacion_id}/contactar",
    response_model=ParticipacionRead,
)
def registrar_contacto(
    participacion_id: UUID,
    data: RegistrarContactoRequest,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_participacion(
        db,
        usuario,
        participacion_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return ParticipacionService.registrar_contacto(
        db,
        participacion_id,
        data.motivo,
    )


@router.post(
    "/{participacion_id}/iniciar",
    response_model=ParticipacionRead,
)
def iniciar_participacion(
    participacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_participacion(
        db,
        usuario,
        participacion_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return ParticipacionService.iniciar(
        db,
        participacion_id,
    )


@router.post(
    "/{participacion_id}/completar",
    response_model=ParticipacionRead,
)
def completar_participacion(
    participacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_participacion(
        db,
        usuario,
        participacion_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return ParticipacionService.completar(
        db,
        participacion_id,
    )


@router.post(
    "/{participacion_id}/rechazar",
    response_model=ParticipacionRead,
)
def rechazar_participacion(
    participacion_id: UUID,
    data: ParticipacionEstadoRequest,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_participacion(
        db,
        usuario,
        participacion_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return ParticipacionService.rechazar(
        db,
        participacion_id,
        data.motivo,
    )


@router.post(
    "/{participacion_id}/no-responde",
    response_model=ParticipacionRead,
)
def marcar_no_responde(
    participacion_id: UUID,
    data: ParticipacionEstadoRequest,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_participacion(
        db,
        usuario,
        participacion_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return ParticipacionService.marcar_no_responde(
        db,
        participacion_id,
        data.motivo,
    )


@router.post(
    "/{participacion_id}/abandonar",
    response_model=ParticipacionRead,
)
def abandonar_participacion(
    participacion_id: UUID,
    data: ParticipacionEstadoRequest,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_participacion(
        db,
        usuario,
        participacion_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return ParticipacionService.abandonar(
        db,
        participacion_id,
        data.motivo,
    )


@router.post(
    "/{participacion_id}/inhabilitar",
    response_model=ParticipacionRead,
)
def inhabilitar_participacion(
    participacion_id: UUID,
    data: ParticipacionEstadoRequest,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_participacion(
        db,
        usuario,
        participacion_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return ParticipacionService.inhabilitar(
        db,
        participacion_id,
        data.motivo,
    )