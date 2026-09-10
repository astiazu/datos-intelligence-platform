# app/api/routes/respuesta_router.py
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import (
    get_current_user,
    require_platform_admin,
)
from app.api.dependencies.tenant import (
    verificar_acceso_participacion,
    verificar_acceso_pregunta,
    verificar_acceso_respuesta,
)
from app.core.database import get_db
from app.models.enums import RolUsuarioCliente
from app.models.usuario import Usuario
from app.schemas.respuesta import (
    RespuestaCreate,
    RespuestaUpdate,
    RespuestaRead,
)
from app.services.respuesta_service import RespuestaService


router = APIRouter(
    prefix="/respuestas",
    tags=["Respuestas"],
)


@router.get(
    "",
    response_model=list[RespuestaRead],
)
def listar_respuestas(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_platform_admin),
):
    return RespuestaService.listar(db)


@router.get(
    "/participacion/{participacion_id}",
    response_model=list[RespuestaRead],
)
def listar_respuestas_por_participacion(
    participacion_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_participacion(
        db,
        usuario,
        participacion_id,
    )

    return RespuestaService.listar_por_participacion(
        db,
        participacion_id,
    )


@router.get(
    "/pregunta/{pregunta_id}",
    response_model=list[RespuestaRead],
)
def listar_respuestas_por_pregunta(
    pregunta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_pregunta(
        db,
        usuario,
        pregunta_id,
    )

    return RespuestaService.listar_por_pregunta(
        db,
        pregunta_id,
    )


@router.get(
    "/{respuesta_id}",
    response_model=RespuestaRead,
)
def obtener_respuesta(
    respuesta_id: UUID,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_respuesta(
        db,
        usuario,
        respuesta_id,
    )

    return RespuestaService.obtener(
        db,
        respuesta_id,
    )


@router.post(
    "",
    response_model=RespuestaRead,
    status_code=status.HTTP_201_CREATED,
)
def crear_respuesta(
    data: RespuestaCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_participacion(
        db,
        usuario,
        data.participacion_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    verificar_acceso_pregunta(
        db,
        usuario,
        data.pregunta_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return RespuestaService.crear(
        db,
        data,
    )


@router.patch(
    "/{respuesta_id}",
    response_model=RespuestaRead,
)
def actualizar_respuesta(
    respuesta_id: UUID,
    data: RespuestaUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    verificar_acceso_respuesta(
        db,
        usuario,
        respuesta_id,
        roles_permitidos=(
            RolUsuarioCliente.ADMIN_CLIENTE,
            RolUsuarioCliente.OPERADOR,
        ),
    )

    return RespuestaService.actualizar(
        db,
        respuesta_id,
        data,
    )